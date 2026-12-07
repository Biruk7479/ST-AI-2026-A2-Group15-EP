#!/usr/bin/env python
"""GO/NO-GO gate, stages G0, G1, G2, G3 on Tier 1 (DESIGN.md section 11).

    python experiments/gate.py --require-clean       # the recorded run: all stages, both datasets, data seeds 0-9
    python experiments/gate.py --seeds 0 --stages G0 G1          # quick look
    python experiments/gate.py --seeds 0 --stages G3             # G3 only (it runs on data seed 0 of each dataset)
    python experiments/gate.py --aggregate           # only rebuild the summary from saved cells

Ground-truth labels are used here for EVALUATION and for scoring the true partition only (as section 11
prescribes); nothing in src/sdps ever sees them. Each (dataset, seed) cell is saved as one JSON file in
results/gate/tier1/cells/, stages are merged into it, and the summary files are rebuilt from those files.
G3 runs the swarm and random search 30 times each on data seed 0 (Task 3); see stage_g3.
Exit codes: 0 ok, 2 a G3 run beat the exhaustive optimum (impossible: stop, see DESIGN.md section 11), 3 --require-clean refused.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import subprocess
import sys
import time
from dataclasses import replace
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import scipy                                                        # noqa: E402
import sklearn                                                      # noqa: E402
from sklearn.cluster import KMeans                                  # noqa: E402
from sklearn.datasets import make_circles, make_moons              # noqa: E402
from scipy.stats import wilcoxon                                    # noqa: E402
from sklearn.metrics import adjusted_rand_score, silhouette_score  # noqa: E402

from dmep.fitness import FitnessConfig, assign, fitness_terms      # noqa: E402
from dmep.graph import components                                   # noqa: E402
from dmep.pool import precompute                                    # noqa: E402
from dmep.swarm import SwarmConfig, n_evaluations, run_swarm       # noqa: E402
from baselines.random_search import run_random_search              # noqa: E402

# ---- thresholds, exactly as written in DESIGN.md section 11 ------------------------------------------------
G0_MIN_POOL_PER_CLASS = 5
G1_MARGIN = 0.20
G1_N_RANDOM = 1000
G2_ARI = 0.95
G2_KS = (2, 3)
N_POINTS = 500
ALL_STAGES = ("G0", "G1", "G2", "G3")
G3_RUNS = 30                # section 11 stage G3: 30 seeds
G3_MIN_OK = 27              # ... in >= 27/30 runs
G3_TOL = 0.01               # final f within 0.01 of the exhaustive k=2 optimum
G3_ARI = 0.95
G3_DATA_SEED = 0            # G3 uses data seed 0 of each dataset
G3_STOP_GAP = -1e-9         # a run BELOW the exhaustive optimum is impossible: stop the gate
KSEL_SEC9_CAP = 15          # section 9 uses k in [2, min(kmax, 15)]; section 11 (gated here) uses [2, kmax]. Both are logged.

TIER1 = {
    "moons": lambda seed: make_moons(n_samples=N_POINTS, noise=0.05, random_state=seed),
    "circles": lambda seed: make_circles(n_samples=N_POINTS, factor=0.5, noise=0.05, random_state=seed),
}
TIER2 = {   # C17: report-only datasets; circles keep factor=0.5 as in Tier 1
    "moons": lambda seed: make_moons(n_samples=N_POINTS, noise=0.15, random_state=seed),
    "circles": lambda seed: make_circles(n_samples=N_POINTS, factor=0.5, noise=0.08, random_state=seed),
}
TIERS = {1: TIER1, 2: TIER2}
DEFAULT_YAML = ROOT / "experiments" / "configs" / "default.yaml"
DEFAULT_OUT = ROOT / "results" / "gate" / "tier1"
DEFAULT_OUT_T2 = ROOT / "results" / "gate" / "tier2"


# ---- config, provenance -----------------------------------------------------------------------------------
def load_defaults(path=DEFAULT_YAML) -> tuple[dict, str]:
    d = yaml.safe_load(Path(path).read_text())
    h = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:12]
    return d, h


def git_state() -> dict:
    """Commit hash and whether the CODE has uncommitted changes. results/ is excluded: the gate's own
    output files must not make the tree look dirty."""
    def run(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    try:
        inside = run("rev-parse", "--is-inside-work-tree") == "true"
    except OSError:
        inside = False
    if not inside:
        # Not a git checkout (e.g. a zip of the repository): provenance is the content hash of src/ and
        # experiments/ (run_all.code_tree), which changes whenever any code file changes.
        return {"commit": "none", "dirty": False, "vcs": "content-hash"}
    commit = run("rev-parse", "HEAD") or "unknown"
    dirty = bool(run("status", "--porcelain", "--", ".", ":(exclude)results")) or commit == "unknown"
    return {"commit": commit, "dirty": dirty}


def to_py(o):
    if isinstance(o, dict):
        return {str(k): to_py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [to_py(v) for v in o]
    if isinstance(o, np.ndarray):
        return to_py(o.tolist())
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


# ---- the gate's partition score (section 11) ------------------------------------------------------------------
def partition_score(T: np.ndarray, part, cfg: FitnessConfig) -> dict:
    """Score a labelled partition with the algorithm's own fitness.

    Per cluster, the medoid is the pool point with the smallest summed geodesic distance to the cluster's
    members. The assignment stays as given by `part` (no reassignment): a_i is the distance to the own
    cluster's medoid, b_i the distance to the nearest *other* medoid. cluster sizes come from `part`.
    score = -MS + lambda * Pen + eps * k / kmax.  For part = P(S) with S its own medoids this equals f(S).
    """
    part = np.asarray(part)
    _, inv = np.unique(part, return_inverse=True)
    inv = inv.ravel()
    k = int(inv.max()) + 1
    if k < 2:
        raise ValueError("a partition needs >= 2 clusters")
    N = T.shape[1]
    med = np.empty(k, dtype=np.int64)
    for c in range(k):
        members = np.flatnonzero(inv == c)
        med[c] = int(np.argmin(T[:, members].sum(axis=1, dtype=np.float64)))   # lowest pool index on ties
    Dm = T[med].astype(np.float64)                                              # (k, N)
    cols = np.arange(N)
    a = Dm[inv, cols]
    other = Dm.copy()
    other[inv, cols] = np.inf
    b = other.min(axis=0)
    mx = np.maximum(a, b)
    s = np.divide(b - a, mx, out=np.zeros(N), where=mx > 0.0)                   # 0/0 -> 0; s may be < 0 here
    ms = float(s.mean())
    n = np.bincount(inv, minlength=k)
    pen = float(np.maximum(0.0, 1.0 - n / cfg.n_min).mean())
    return {"score": float(-ms + cfg.lam * pen + cfg.eps * k / cfg.kmax), "ms": ms, "pen": pen, "k": k,
            "n": n.tolist(), "medoids": med.tolist()}


def exhaustive(T: np.ndarray, cfg: FitnessConfig, ks=G2_KS):
    """Best set of every size in ks by brute force with the real fitness. Returns ({k: (f, S)}, #evaluations)."""
    m = T.shape[0]
    best, count = {}, 0
    for k in ks:
        bf, bS = np.inf, None
        for S in combinations(range(m), k):
            f = fitness_terms(T, S, cfg).f
            count += 1
            if f < bf:                                   # strict: first (lexicographic) set wins ties
                bf, bS = f, S
        best[k] = (float(bf), list(bS))
    return best, count


# ---- cell set-up ------------------------------------------------------------------------------------------
def make_cell(dataset: str, seed: int, defaults: dict, tier: int = 1):
    X, y = TIERS[tier][dataset](seed)
    g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
    m = None if pl["m"] == "auto" else int(pl["m"])
    pre = precompute(X, K=int(g["K"]), p=float(g["p"]), m=m, drop_pct=float(pl["drop_pct"]))
    cfg = replace(FitnessConfig.from_N(len(X)), kmin=int(fi["kmin"]), lam=float(fi["lam"]), eps=float(fi["eps"]))
    return X, y, pre, cfg


# ---- stages -----------------------------------------------------------------------------------------------
def stage_g0(y, pre) -> dict:
    classes = np.unique(y)
    per_class = {int(c): int(np.sum(y[pre.C] == c)) for c in classes}
    n_comp, lab = components(pre.G)
    return {"pool_size": int(len(pre.C)), "allowed": int(len(pre.allowed)), "pool_per_class": per_class,
            "min_pool_per_class": min(per_class.values()), "n_components": n_comp,
            "components_ari": float(adjusted_rand_score(y, lab)),
            "Lambda": float(pre.Lam),
            "pass": min(per_class.values()) >= G0_MIN_POOL_PER_CLASS}


def stage_g1(y, pre, cfg, seed, n_random=G1_N_RANDOM) -> dict:
    Z, T, N = pre.Z, pre.T, len(y)
    true = partition_score(T, y, cfg)

    def km(k):
        return KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=seed).fit_predict(Z)

    k_true = len(np.unique(y))
    lab_true_k = km(k_true)
    sc_true_k = partition_score(T, lab_true_k, cfg)

    sil, labs = {}, {}
    for k in range(2, cfg.kmax + 1):
        labs[k] = lab_true_k if k == k_true else km(k)
        sil[k] = float(silhouette_score(Z, labs[k]))
    k_sel = max(sil, key=lambda k: (sil[k], -k))                                   # section 11: [2, kmax]
    k_sel9 = max((k for k in sil if k <= KSEL_SEC9_CAP), key=lambda k: (sil[k], -k))   # section 9 range, report-only
    sc_sel = partition_score(T, labs[k_sel], cfg)
    sc_sel9 = partition_score(T, labs[k_sel9], cfg)

    rng = np.random.default_rng([seed, 11])
    base = np.repeat([0, 1], [N - N // 2, N // 2])
    rand = np.array([partition_score(T, rng.permutation(base), cfg)["score"] for _ in range(n_random)])

    m1 = sc_true_k["score"] - true["score"]
    m2 = sc_sel["score"] - true["score"]
    m3 = float(rand.min() - true["score"])
    return {
        "score_true": true["score"], "ms_true": true["ms"], "pen_true": true["pen"],
        "kmeans_true_k": k_true, "score_kmeans_true_k": sc_true_k["score"], "ari_kmeans_true_k": float(adjusted_rand_score(y, lab_true_k)),
        "k_sel": int(k_sel), "score_kmeans_ksel": sc_sel["score"], "ari_kmeans_ksel": float(adjusted_rand_score(y, labs[k_sel])),
        "k_sel_section9": int(k_sel9), "score_kmeans_ksel_section9": sc_sel9["score"],
        "silhouette_by_k": sil,
        "n_random": int(n_random), "random_min": float(rand.min()), "random_mean": float(rand.mean()),
        "margin_vs_kmeans_true_k": float(m1), "margin_vs_kmeans_ksel": float(m2), "margin_vs_random_min": m3,
        "pass_1": bool(m1 >= G1_MARGIN), "pass_2": bool(m2 >= G1_MARGIN), "pass_3": bool(m3 > 0.0),
        "pass": bool(m1 >= G1_MARGIN and m2 >= G1_MARGIN and m3 > 0.0),
    }


def stage_g2(y, pre, cfg) -> dict:
    best, count = exhaustive(pre.T, cfg)
    f2, S2 = best[2]
    f3, S3 = best[3]
    S_star, f_star = (S2, f2) if f2 < f3 else (S3, f3)
    _, lab = assign(pre.T, S_star)
    ari = float(adjusted_rand_score(y, lab))
    ms_terms = fitness_terms(pre.T, S_star, cfg)
    ok_k = len(S_star) == 2
    return {"m": int(pre.T.shape[0]), "evaluations": int(count),
            "best_f_k2": f2, "best_set_k2": S2, "best_f_k3": f3, "best_set_k3": S3,
            "gap_k3_minus_k2": float(f3 - f2),
            "S_star": S_star, "k_star": len(S_star), "f_star": float(f_star),
            "medoid_data_indices": pre.C[S_star].tolist(), "cluster_sizes": ms_terms.n.tolist(),
            "ms_star": ms_terms.ms, "pen_star": ms_terms.pen, "ari_star": ari,
            "pass_1": bool(ok_k), "pass_2": bool(ari >= G2_ARI), "pass": bool(ok_k and ari >= G2_ARI)}


def _search_record(res, pre, y, f_opt2: float, seed: int) -> dict:
    """One G3 run as logged: final f, signed gap to the exhaustive k=2 optimum, final k, ARI (evaluation only)."""
    _, lab = assign(pre.T, res.S)
    return {"seed": int(seed), "f": float(res.f), "gap": float(res.f - f_opt2),
            "within": bool(res.f <= f_opt2 + G3_TOL),                  # exactly the section 11 wording
            "k": int(res.k),
            "S": res.S.tolist(), "medoid_data_indices": pre.C[res.S].tolist(),
            "ari": float(adjusted_rand_score(y, lab)), "evaluations": int(res.evaluations),
            "seconds": float(res.seconds), "best_so_far": res.best_so_far.tolist(),
            "mean_f": res.mean_f.tolist(), "gbest_k": res.gbest_k.tolist()}


def g3_tally(runs: list) -> dict:
    """Counts used by the G3 criteria, plus the signed gaps and final sizes that are logged (not gated)."""
    gaps = [r["gap"] for r in runs]
    ks = [r["k"] for r in runs]
    return {"n_runs": len(runs), "n_within": int(sum(r["within"] for r in runs)),
            "n_ari": int(sum(r["ari"] >= G3_ARI for r in runs)),
            "min_gap": float(min(gaps)), "max_gap": float(max(gaps)), "median_gap": float(np.median(gaps)),
            "final_k_counts": {str(k): ks.count(k) for k in sorted(set(ks))},
            "mean_f": float(np.mean([r["f"] for r in runs])), "median_f": float(np.median([r["f"] for r in runs])),
            "mean_ari": float(np.mean([r["ari"] for r in runs]))}


def stage_g3(y, pre, cfg, scfg, n_runs=G3_RUNS, g2_best_f_k2=None, tier=1, g2_best_f_k3=None) -> dict:
    """Stage G3 (section 11): the swarm finds the optimum. Labels are used for the ARI only, after the search.

    f_opt2 is the exhaustive k=2 optimum, recomputed here (C(m,2) evaluations) and cross-checked against the
    G2 stage of the same cell when it is given. Swarm and random search run with seeds 0..n_runs-1 at the same
    exact budget P*(Tmax+1). Gated: f_final <= f_opt2 + 0.01 in >= 27/30 and ARI >= 0.95 in >= 27/30.
    Reported, not gated: swarm vs random search. A run with gap < -1e-9 is impossible (the exhaustive search
    already covers every k=2 set and G2 requires the global optimum to have k=2): it marks the stage
    inconsistent and stops the gate. n_runs != 30 can never pass (rehearsal only).
    """
    best, count = exhaustive(pre.T, cfg, ks=(2, 3) if tier == 2 else (2,))   # Tier 2 also needs the k=3 optimum (C18)
    f_opt2, S_opt2 = best[2]
    f_opt3 = best[3][0] if 3 in best else None
    sw = [_search_record(run_swarm(pre.T, cfg, scfg, s), pre, y, f_opt2, s) for s in range(n_runs)]
    rs = [_search_record(run_random_search(pre.T, cfg, scfg, s), pre, y, f_opt2, s) for s in range(n_runs)]
    t_sw, t_rs = g3_tally(sw), g3_tally(rs)

    d = np.array([a["f"] - b["f"] for a, b in zip(sw, rs)])
    p_value = None
    if (np.abs(d) > 1e-12).any():
        try:
            p_value = float(wilcoxon(d).pvalue)
        except ValueError:
            p_value = None
    comparison = {"swarm_better": int(np.sum(d < -1e-12)), "equal": int(np.sum(np.abs(d) <= 1e-12)),
                  "swarm_worse": int(np.sum(d > 1e-12)), "wilcoxon_p_two_sided": p_value,
                  "note": "report only; same data seed, equal budget"}

    def impossible(r):      # Tier 1: any gap < -1e-9. Tier 2 (C18): below the exhaustive optimum of the run's OWN size
        if tier == 1:
            return r["gap"] < G3_STOP_GAP
        return (r["k"] == 2 and r["f"] < f_opt2 + G3_STOP_GAP) or (f_opt3 is not None and r["k"] == 3 and r["f"] < f_opt3 + G3_STOP_GAP)
    stop = []
    n_imp = sum(impossible(r) for r in sw + rs)
    if n_imp:
        stop.append(f"{n_imp} run(s) below the exhaustive optimum of their size (tier {tier}; min gap swarm {t_sw['min_gap']:.3g}, random {t_rs['min_gap']:.3g})")
    if g2_best_f_k2 is not None and abs(g2_best_f_k2 - f_opt2) > 1e-12:
        stop.append(f"G2's best_f_k2 {g2_best_f_k2!r} differs from the recomputed optimum {f_opt2!r} (stale G2 cell?)")
    if tier == 2 and g2_best_f_k3 is not None and abs(g2_best_f_k3 - f_opt3) > 1e-12:
        stop.append(f"G2's best_f_k3 {g2_best_f_k3!r} differs from the recomputed optimum {f_opt3!r} (stale G2 cell?)")
    below = {name: [r for r in runs if r["f"] < f_opt2 + G3_STOP_GAP] for name, runs in (("swarm", sw), ("random", rs))}
    n_below = {name: len(v) for name, v in below.items()}
    below_ks = {name: sorted({r["k"] for r in v}) for name, v in below.items()}
    g21 = not any(below.values())          # C18: any run below best_f_k2 means "global minimum has k=2" is not certified
    pass_1, pass_2 = t_sw["n_within"] >= G3_MIN_OK, t_sw["n_ari"] >= G3_MIN_OK
    full = n_runs == G3_RUNS
    return {"tier": int(tier), "f_opt3": None if f_opt3 is None else float(f_opt3), "g21_certified": bool(g21),
            "n_below_k2": n_below, "below_k2_ks": below_ks,
            "f_opt2": float(f_opt2), "S_opt2": list(S_opt2), "medoid_data_indices_opt2": pre.C[list(S_opt2)].tolist(),
            "exhaustive_evaluations": int(count), "budget_evaluations": int(n_evaluations(scfg)),
            "swarm_config": scfg.to_dict(), "n_runs": int(n_runs),
            "swarm": t_sw, "random": t_rs, "comparison": comparison,
            "runs": {"swarm": sw, "random": rs},
            "pass_1": bool(pass_1), "pass_2": bool(pass_2),
            "inconsistent": bool(stop), "stop_reason": "; ".join(stop),
            "pass": bool(pass_1 and pass_2 and full and not stop)}


# ---- running and saving cells ---------------------------------------------------------------------------------
def cell_path(out: Path, dataset: str, seed: int) -> Path:
    return out / "cells" / f"{dataset}_s{seed}.json"


def run_cell(dataset, seed, stages, defaults, dhash, out: Path, n_random=G1_N_RANDOM, git=None, g3_runs=G3_RUNS, tier=1) -> dict:
    path = cell_path(out, dataset, seed)
    cell = json.loads(path.read_text()) if path.exists() else {"dataset": dataset, "data_seed": seed, "stages": {}}
    X, y, pre, cfg = make_cell(dataset, seed, defaults, tier)
    cell["tier"] = int(tier)
    cell["n"] = int(len(X))
    cell["config"] = {"kmin": cfg.kmin, "kmax": cfg.kmax, "n_min": cfg.n_min, "lam": cfg.lam, "eps": cfg.eps}
    cell["precompute_seconds"] = pre.timings
    if "G3" in stages and seed != G3_DATA_SEED:
        raise ValueError(f"G3 runs on data seed {G3_DATA_SEED} only, not {seed}")
    scfg = SwarmConfig.from_dict(defaults["swarm"])
    funcs = {"G0": lambda: stage_g0(y, pre), "G1": lambda: stage_g1(y, pre, cfg, seed, n_random),
             "G2": lambda: stage_g2(y, pre, cfg),
             "G3": lambda: stage_g3(y, pre, cfg, scfg, g3_runs, cell["stages"].get("G2", {}).get("best_f_k2"),
                                    tier, cell["stages"].get("G2", {}).get("best_f_k3"))}
    for st in stages:
        t0 = time.perf_counter()
        res = funcs[st]()
        res["meta"] = {"seconds": time.perf_counter() - t0, "defaults_hash": dhash, "git": git or git_state(),
                       "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        cell["stages"][st] = res
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(to_py(cell), indent=1))
    return cell


# ---- aggregation -------------------------------------------------------------------------------------------------
def load_cells(out: Path, datasets, seeds) -> list[dict]:
    cells = []
    for d in datasets:
        for s in seeds:
            p = cell_path(out, d, s)
            if p.exists():
                cells.append(json.loads(p.read_text()))
    return cells


def summarise(cells: list[dict], stages=ALL_STAGES, expected: dict | None = None) -> dict:
    """Stage-level verdicts. A stage passes only if it was run and passed in EVERY requested cell.

    `expected` (optional) maps stage -> number of cells that a complete run has; fewer cells run is INCOMPLETE.
    """
    verdict = {}
    for st in stages:
        have = [c for c in cells if st in c["stages"]]
        passed = [c for c in have if c["stages"][st]["pass"]]
        verdict[st] = {"cells_run": len(have), "cells_passed": len(passed),
                       "expected": (expected or {}).get(st),
                       "failed": [f'{c["dataset"]}_s{c["data_seed"]}' for c in have if not c["stages"][st]["pass"]],
                       "inconsistent": [f'{c["dataset"]}_s{c["data_seed"]}' for c in have if c["stages"][st].get("inconsistent")]}
    return verdict


def provenance(cells: list[dict], stages=ALL_STAGES) -> dict:
    """Per stage: {(commit, dirty, defaults_hash): number of cells}, read from each cell's stage meta."""
    out = {}
    for st in stages:
        combos = {}
        for c in cells:
            if st in c["stages"]:
                m = c["stages"][st]["meta"]
                key = (m["git"]["commit"], bool(m["git"]["dirty"]), m["defaults_hash"])
                combos[key] = combos.get(key, 0) + 1
        out[st] = combos
    return out


def rows_for_csv(cells: list[dict]) -> list[dict]:
    rows = []
    for c in cells:
        r = {"dataset": c["dataset"], "data_seed": c["data_seed"]}
        s = c["stages"]
        if "G0" in s:
            g = s["G0"]
            r.update(g0_min_pool_per_class=g["min_pool_per_class"], g0_n_components=g["n_components"],
                     g0_components_ari=round(g["components_ari"], 4), g0_pass=g["pass"])
        if "G1" in s:
            g = s["G1"]
            r.update(g1_score_true=round(g["score_true"], 5), g1_kmeans_true_k=round(g["score_kmeans_true_k"], 5),
                     g1_k_sel=g["k_sel"], g1_kmeans_ksel=round(g["score_kmeans_ksel"], 5),
                     g1_random_min=round(g["random_min"], 5), g1_margin1=round(g["margin_vs_kmeans_true_k"], 4),
                     g1_margin2=round(g["margin_vs_kmeans_ksel"], 4), g1_margin3=round(g["margin_vs_random_min"], 4),
                     g1_pass=g["pass"])
        if "G2" in s:
            g = s["G2"]
            r.update(g2_k_star=g["k_star"], g2_f_star=round(g["f_star"], 5), g2_gap_k3_minus_k2=round(g["gap_k3_minus_k2"], 6),
                     g2_ari=round(g["ari_star"], 4), g2_pass=g["pass"])
        if "G3" in s:
            g = s["G3"]
            r.update(g3_f_opt2=round(g["f_opt2"], 5), g3_swarm_within=f'{g["swarm"]["n_within"]}/{g["n_runs"]}',
                     g3_swarm_ari_ok=f'{g["swarm"]["n_ari"]}/{g["n_runs"]}', g3_min_gap=round(g["swarm"]["min_gap"], 6),
                     g3_max_gap=round(g["swarm"]["max_gap"], 6), g3_final_k=json.dumps(g["swarm"]["final_k_counts"]),
                     g3_random_within=f'{g["random"]["n_within"]}/{g["n_runs"]}', g3_pass=g["pass"])
        rows.append(r)
    return rows


def write_summary(out: Path, cells, stages, defaults_hash, expected: dict | None = None, tier: int = 1) -> str:
    verdict = summarise(cells, stages, expected)
    prov = provenance(cells, stages)
    git = git_state()
    lines = [f"# Gate record: Tier {tier}, stages " + ", ".join(stages), "",
             f"- generated {datetime.now(timezone.utc).isoformat(timespec='seconds')}  |  git {git['commit'][:10]}"
             f"{' (UNCOMMITTED CHANGES)' if git['dirty'] else ''}  |  defaults hash {defaults_hash}",
             f"- python {platform.python_version()}, numpy {np.__version__}, scipy {scipy.__version__}, sklearn {sklearn.__version__}", ""]
    for st in stages:
        v = verdict[st]
        if v["cells_run"] == 0:
            status = "NOT RUN"
        elif v["inconsistent"]:
            status = "STOPPED (inconsistent)"
        elif v["cells_passed"] < v["cells_run"]:
            status = "FAIL"
        elif v["expected"] is not None and v["cells_run"] < v["expected"]:
            status = "INCOMPLETE"
        else:
            status = "PASS"
        if tier == 2:       # report-only labels (C19); G3 is "not certified" if any run is below best_f_k2 (C18)
            g3s = [c["stages"]["G3"] for c in cells if "G3" in c["stages"]]
            if st == "G3" and status in ("PASS", "FAIL") and any(not g.get("g21_certified", True) for g in g3s):
                status = "not certified (G2.1)"
            else:
                status = {"PASS": "criteria met", "FAIL": "criteria not met"}.get(status, status)
        exp = f" of {v['expected']} expected" if v["expected"] is not None else ""
        lines.append(f"- **{st}: {status}**  ({v['cells_passed']}/{v['cells_run']} cells{exp})"
                     + (f"  failed: {', '.join(v['failed'])}" if v["failed"] else ""))
    lines += ["", "Provenance of each stage's cells (commit, tree, defaults hash), from the cells' own meta:"]
    for st in stages:
        for (commit, dirty, dh), n in sorted(prov[st].items()):
            lines.append(f"- {st}: commit {commit[:10]} {'UNCOMMITTED CHANGES' if dirty else 'clean'}, defaults {dh}  ({n} cells)")
    keys_all = {k for st in stages for k in prov[st]}
    one = len({(c, d, h) for (c, d, h) in keys_all}) == 1 and not any(d for (_, d, _) in keys_all)
    lines += [f"- single commit, clean tree, one defaults hash across all stages: **{'YES' if one else 'NO'}**",
              ("- The gate passes only when G0, G1, G2 and G3 all pass, on both datasets, from one clean commit."
               if tier == 1 else "- Tier 2 is report-only (C19): it gates nothing."), ""]
    g3_cells = [c for c in cells if "G3" in c["stages"]]
    if g3_cells:
        lines += ["G3 detail (swarm vs random search is report-only, not gated):", "",
                  "| dataset | f_opt2 | swarm within 0.01 | swarm ARI>=0.95 | gap min / median / max | final k | random within 0.01 | swarm better/equal/worse | wilcoxon p |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for c in g3_cells:
            g = c["stages"]["G3"]
            sw, cmp_ = g["swarm"], g["comparison"]
            lines.append(f"| {c['dataset']} | {g['f_opt2']:.5f} | {sw['n_within']}/{g['n_runs']} | {sw['n_ari']}/{g['n_runs']} | "
                         f"{sw['min_gap']:.2e} / {sw['median_gap']:.2e} / {sw['max_gap']:.2e} | {sw['final_k_counts']} | "
                         f"{g['random']['n_within']}/{g['n_runs']} | {cmp_['swarm_better']}/{cmp_['equal']}/{cmp_['swarm_worse']} | "
                         f"{cmp_['wilcoxon_p_two_sided']} |")
        for c in g3_cells:
            if c["stages"]["G3"]["inconsistent"]:
                lines.append(f"\n**STOP {c['dataset']}: {c['stages']['G3']['stop_reason']}**")
        if tier == 2:
            lines.append("")
            for c in g3_cells:
                g = c["stages"]["G3"]
                nb, ks = g.get("n_below_k2", {}), g.get("below_k2_ks", {})
                lines.append(f"- {c['dataset']}: G2.1 (global minimum has k=2) "
                             f"{'certified' if g.get('g21_certified', True) else 'NOT CERTIFIED'}; runs with f < best_f_k2 - 1e-9: "
                             f"swarm {nb.get('swarm', 0)} (k {ks.get('swarm', [])}), random {nb.get('random', 0)} (k {ks.get('random', [])})")
        lines.append("")
    rows = rows_for_csv(cells)
    if rows:
        keys = []
        for r in rows:
            keys += [k for k in r if k not in keys]
        lines += ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
        for r in rows:
            lines.append("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |")
        with open(out / f"gate_tier{tier}_cells.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    text = "\n".join(lines) + "\n"
    (out / f"gate_tier{tier}_summary.md").write_text(text)
    return text


# ---- main -------------------------------------------------------------------------------------------------------
def parse_seeds(s: str) -> list[int]:
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stages", nargs="+", default=list(ALL_STAGES), choices=list(ALL_STAGES))
    ap.add_argument("--seeds", default="0-9")
    ap.add_argument("--datasets", nargs="+", default=list(TIER1), choices=list(TIER1))
    ap.add_argument("--tier", type=int, choices=[1, 2], default=1, help="2 = report-only Tier 2 datasets (C17-C19)")
    ap.add_argument("--out", default=None, help="default: results/gate/tier1 or results/gate/tier2")
    ap.add_argument("--defaults", default=str(DEFAULT_YAML))
    ap.add_argument("--aggregate", action="store_true", help="do not compute, only rebuild the summary from saved cells")
    ap.add_argument("--require-clean", action="store_true", help="refuse to compute on a tree with uncommitted code (use for recorded runs)")
    args = ap.parse_args(argv)

    out = Path(args.out) if args.out else (DEFAULT_OUT if args.tier == 1 else DEFAULT_OUT_T2)
    out.mkdir(parents=True, exist_ok=True)
    defaults, dhash = load_defaults(args.defaults)
    seeds = parse_seeds(args.seeds)
    git = git_state()
    if git["dirty"] and not args.aggregate:
        if args.require_clean:
            print("REFUSED: the git tree has uncommitted changes; commit the code first (--require-clean).")
            return 3
        print("WARNING: the git tree has uncommitted changes; commit before the run that becomes the gate record.\n")
    print(f"defaults hash {dhash}, stages {args.stages}, datasets {args.datasets}, data seeds {seeds}")

    if not args.aggregate:
        for d in args.datasets:
            for s in seeds:
                todo = [st for st in args.stages if st != "G3" or s == G3_DATA_SEED]     # G3 only on data seed 0
                if not todo:
                    continue
                t0 = time.perf_counter()
                cell = run_cell(d, s, todo, defaults, dhash, out, git=git, tier=args.tier)
                bits = " ".join(f"{st}:{'ok' if cell['stages'][st]['pass'] else 'FAIL'}" for st in todo)
                print(f"[{d} seed {s}] {bits}  ({time.perf_counter() - t0:.1f}s)", flush=True)

    cells = load_cells(out, args.datasets, seeds)
    expected = {st: len(args.datasets) * len(seeds) for st in ("G0", "G1", "G2")}
    expected["G3"] = len(args.datasets) if G3_DATA_SEED in seeds else 0
    print()
    print(write_summary(out, cells, ALL_STAGES, dhash, expected, tier=args.tier))
    stopped = [f'{c["dataset"]}_s{c["data_seed"]}' for c in cells if c["stages"].get("G3", {}).get("inconsistent")]
    if stopped:
        print(f"GATE STOPPED: inconsistent G3 in {', '.join(stopped)}. Do not tune or patch; see DESIGN.md section 11.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())