#!/usr/bin/env python
"""Task 5a: the experiment runner (DESIGN.md section 9). One JSON record per (dataset, method, seed).

    python experiments/run_all.py --dry-run                        # what would run, nothing computed
    python experiments/run_all.py --seeds 0-1 --out results/runs_test --workers 4     # the 2-seed test
    python experiments/run_all.py --report-times --out results/runs_test --workers 4  # timings and 30-seed projection
    python experiments/run_all.py --workers 4                      # the real run: seeds 0-29, all methods, all datasets

Methods: sdps, random_search, kmeanspp_true_k, kmeanspp_ksel, woa_true_k, woa_ksel (seeded, one record per seed) and
dbscan, cc_diagnostic (deterministic, one record per dataset, file <method>_det.json).
Baselines receive the z-scored data and, for the true-k modes, k as an integer; the ground-truth labels are used
only here, after the run, to score ARI and NMI.

Records live in <out>/<dataset>/<method>_s<seed>.json and carry seed, defaults hash, git commit, code tree hash,
per-generation fitness (best_so_far, plus mean_f and gbest_k in extra for the swarm and random search), medoid data
indices, k, ARI, NMI, labels hash, cluster sizes, stage timings and package versions. Labels themselves are stored
only for N <= 2000 (for figures).

Rules enforced here: refuses a tree with uncommitted code (results/ excluded) unless --allow-dirty; resumable (an
existing valid record is skipped); refuses to mix records from different code versions or defaults in one out
directory; a failed task writes no record, is listed at the end, and is retried by the next run.
Wall times are measured under parallel load with one BLAS thread per worker: do not use them for scaling claims
(Task 5d runs the scaling study in a single process).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # one BLAS thread per worker; must be set before numpy loads

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
import traceback
from dataclasses import replace
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

import scipy                                                                   # noqa: E402
import sklearn                                                                 # noqa: E402
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score  # noqa: E402

from baselines.adapters import run_dmep, run_random, run_sdps                  # noqa: E402
from baselines.reference import (run_dpc_true_k, run_fasterpam_true_k,       # noqa: E402
                                 run_hdbscan, run_spectral_true_k)
from baselines.cc_diagnostic import run_components                             # noqa: E402
from baselines.dbscan import run_dbscan                                        # noqa: E402
from baselines.kmeanspp import run_kmeanspp_ksel, run_kmeanspp_true_k          # noqa: E402
from baselines.woa_kmedoids import run_woa_ksel, run_woa_true_k                # noqa: E402
from gate import DEFAULT_YAML, git_state, load_defaults, parse_seeds, to_py    # noqa: E402
from dmep import data                                                          # noqa: E402
from dmep.fitness import FitnessConfig                                         # noqa: E402
from dmep.pool import precompute                                               # noqa: E402
from dmep.swarm import SwarmConfig                                             # noqa: E402
from dmep.ep import EPConfig                                                   # noqa: E402
from sklearn.metrics import silhouette_score                                   # noqa: E402

DEFAULT_OUT = ROOT / "results" / "runs"
# DM-EP variants: method -> (EPConfig overrides, precompute overrides). "dmep" is the proposed method.
DMEP_VARIANTS = {
    "dmep": ({}, {}),
    "dmep_true_k": ({"k_fixed": "true"}, {}),             # k given (like the true-k baselines), no birth/death
    "dmep_no_sa": ({"self_adapt": False}, {}),            # ablation: fixed step size
    "dmep_blind_move": ({"guided_move": False}, {}),      # ablation: displacement to a random pool point
    "dmep_blind_birth": ({"guided_birth": False}, {}),    # ablation: birth of a random pool point
    "dmep_no_struct": ({"structural": False}, {}),        # ablation: k never changes after initialisation
    "dmep_all_points": ({}, {"m": "all", "drop_pct": 0.0}),  # every point is a candidate medoid (N <= 2000 only)
    "dmep_no_filter": ({}, {"drop_pct": 0.0}),            # pool without the low-density filter
    "dmep_p1": ({}, {"p": 1.0}),                           # plain (non-Fermat) edge weights
    "dmep_K5": ({}, {"K": 5}),
    "dmep_K15": ({}, {"K": 15}),
    "dmep_K20": ({}, {"K": 20}),
    # revision (phase 3): the mutation schedule, the ABC hybrid and a wider sensitivity sweep
    "dmep_v1": ({"swap_by_sigma": False, "two_factor": False}, {}),  # the phase-2 method: one swap on average, one tau
    "dmep_fixed_swap": ({"swap_by_sigma": False}, {}),    # ablation: two-factor sigma but one swap on average
    "dmep_one_factor": ({"two_factor": False}, {}),       # ablation: sigma sets the swaps, individual tau only
    "dmep_abc": ({"abc_frac": 0.2}, {}),                  # optional ABC hybrid: 20% of evaluations are bee moves
    "dmep_K3": ({}, {"K": 3}),
    "dmep_K7": ({}, {"K": 7}),
    "dmep_K30": ({}, {"K": 30}),
    "dmep_drop5": ({}, {"drop_pct": 5.0}),
    "dmep_drop25": ({}, {"drop_pct": 25.0}),
    "dmep_drop35": ({}, {"drop_pct": 35.0}),
}
ALL_POINTS_MAX_N = 2000
MAIN_METHODS = ["dmep", "dmep_true_k", "sdps", "random_search", "kmeanspp_true_k", "kmeanspp_ksel", "woa_true_k",
                "woa_ksel", "fasterpam_true_k", "spectral_true_k", "dpc_true_k", "dbscan", "hdbscan", "cc_diagnostic"]
STOCHASTIC = [m for m in DMEP_VARIANTS] + ["sdps", "random_search", "kmeanspp_true_k", "kmeanspp_ksel",
                                           "woa_true_k", "woa_ksel", "fasterpam_true_k", "spectral_true_k"]
DETERMINISTIC = ["dbscan", "hdbscan", "dpc_true_k", "cc_diagnostic"]
METHODS = STOCHASTIC + DETERMINISTIC
COST_ORDER = ["woa_ksel", "kmeanspp_ksel", "woa_true_k", "fasterpam_true_k", "spectral_true_k", "dpc_true_k",
              "dmep_all_points"] + [m for m in DMEP_VARIANTS if m != "dmep_all_points"] + [
              "sdps", "random_search", "kmeanspp_true_k", "hdbscan", "dbscan", "cc_diagnostic"]
SIL_SAMPLE = 5000                                                              # Euclidean silhouette sample size
WOA_P, WOA_TMAX = 30, 100                                                      # C20 W9: 30 * 101 = 3,030 evaluations
LABELS_MAX_N = 2000
_CACHE: dict = {}


# ---- provenance ---------------------------------------------------------------------------------------------
def code_tree() -> str:
    """Hash of the git tree objects of src/ and experiments/ at HEAD. Unlike the commit hash it does not change
    when only results/ are committed, so a run that is resumed after committing results is still one code version."""
    def run(*a):
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    try:
        parts = [run("rev-parse", "HEAD:src"), run("rev-parse", "HEAD:experiments")]
    except OSError:
        parts = []
    if parts and all(parts):
        return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]
    # no git checkout: hash the contents of the code that writes run records: every file under src/, this runner,
    # gate.py (imported here) and the config files (sorted by path)
    h = hashlib.sha1()
    files = sorted((ROOT / "src").rglob("*.py")) + [ROOT / "experiments" / "run_all.py",
                                                    ROOT / "experiments" / "gate.py"] + \
        sorted((ROOT / "experiments" / "configs").glob("*.yaml"))
    for p in files:
        if "__pycache__" in p.parts:
            continue
        h.update(str(p.relative_to(ROOT)).encode())
        h.update(p.read_bytes())
    return "c" + h.hexdigest()[:11]


def record_path(out: Path, dataset: str, method: str, seed) -> Path:
    name = f"{method}_det.json" if method in DETERMINISTIC else f"{method}_s{int(seed)}.json"
    return Path(out) / dataset / name


def read_record(path: Path):
    try:
        r = json.loads(Path(path).read_text())
        return r if "ari" in r and "meta" in r else None
    except (OSError, ValueError):
        return None


def scan_conflicts(out: Path, ctree: str, dhash: str) -> list:
    """Existing records written by another code version or other defaults: they must not be mixed with new ones."""
    bad = []
    for p in sorted(Path(out).glob("*/*.json")):
        r = read_record(p)
        if r is None:
            continue
        m = r["meta"]
        if m.get("code_tree") != ctree or m.get("defaults_hash") != dhash:
            bad.append(str(p))
    return bad


# ---- one task -----------------------------------------------------------------------------------------------
def prep(name: str, defaults: dict, over: dict | None = None):
    """Dataset, the deterministic precompute (graph, pool, geodesic table) and the fitness config. Cached per process.

    `over` changes K, p, m or drop_pct for the precompute ablations (m = "all": every point is a candidate)."""
    over = over or {}
    key = (name, tuple(sorted(over.items())))
    if key not in _CACHE:
        ds = data.load(name)
        g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
        K, p = int(over.get("K", g["K"])), float(over.get("p", g["p"]))
        m_raw, drop = over.get("m", pl["m"]), float(over.get("drop_pct", pl["drop_pct"]))
        m = None if m_raw == "auto" else (ds.n if m_raw == "all" else int(m_raw))
        pre = precompute(ds.X, K=K, p=p, m=m, drop_pct=drop)
        fcfg = replace(FitnessConfig.from_N(ds.n), kmin=int(fi["kmin"]), lam=float(fi["lam"]), eps=float(fi["eps"]))
        if len(_CACHE) > 6:                         # keep worker memory bounded (pool tables can be large)
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = (ds, pre, fcfg)
    return _CACHE[key]


def ep_config(method: str, defaults: dict, k_true: int) -> EPConfig:
    over = dict(DMEP_VARIANTS[method][0])
    if over.get("k_fixed") == "true":
        over["k_fixed"] = int(k_true)
    return EPConfig.from_dict({**defaults["ep"], **over})


def run_method(method: str, ds, pre, fcfg, seed, defaults: dict):
    """Call one method. Only z-scored data, the precompute, k as an integer and the seed go in; never labels."""
    Z = pre.Z
    scfg = SwarmConfig.from_dict(defaults["swarm"])
    if method in DMEP_VARIANTS:
        return run_dmep(pre, fcfg, ep_config(method, defaults, ds.k_true), seed, method)
    if method == "sdps":
        return run_sdps(pre, fcfg, scfg, seed)
    if method == "fasterpam_true_k":
        return run_fasterpam_true_k(Z, ds.k_true, seed)
    if method == "spectral_true_k":
        return run_spectral_true_k(Z, ds.k_true, seed)
    if method == "dpc_true_k":
        return run_dpc_true_k(Z, ds.k_true)
    if method == "hdbscan":
        return run_hdbscan(Z)
    if method == "random_search":
        return run_random(pre, fcfg, scfg, seed)
    if method == "kmeanspp_true_k":
        return run_kmeanspp_true_k(Z, ds.k_true, seed)
    if method == "kmeanspp_ksel":
        return run_kmeanspp_ksel(Z, fcfg.kmax, seed)
    if method == "woa_true_k":
        return run_woa_true_k(Z, ds.k_true, seed, WOA_P, WOA_TMAX)
    if method == "woa_ksel":
        return run_woa_ksel(Z, fcfg.kmax, seed, P=WOA_P, Tmax=WOA_TMAX)
    if method == "dbscan":
        return run_dbscan(Z)
    if method == "cc_diagnostic":
        return run_components(pre.G)
    raise KeyError(method)


def euclidean_silhouette(Z: np.ndarray, lab: np.ndarray):
    """Euclidean silhouette on Z (the internal score the topic asks for); a fixed 5,000-point sample above that.
    None when the partition has fewer than 2 or N groups (the score is undefined)."""
    g = np.unique(lab).size
    if g < 2 or g >= lab.size:
        return None
    if lab.size > SIL_SAMPLE:
        return float(silhouette_score(Z, lab, sample_size=SIL_SAMPLE, random_state=0))
    return float(silhouette_score(Z, lab))


def make_record(method, ds, pre, seed, res, meta: dict) -> dict:
    lab = np.asarray(res.labels)
    rec = {
        "dataset": ds.name, "method": method, "seed": None if method in DETERMINISTIC else int(seed),
        "n": ds.n, "d": ds.d, "k_true": ds.k_true, "k": int(res.k),
        "ari": float(adjusted_rand_score(ds.y, lab)), "nmi": float(normalized_mutual_info_score(ds.y, lab)),
        "silhouette": euclidean_silhouette(pre.Z, lab),
        "labels_hash": hashlib.sha1(lab.astype(np.int64).tobytes()).hexdigest()[:16],
        "cluster_sizes": np.bincount(lab).tolist(),
        "medoid_data_indices": None if res.medoids is None else np.asarray(res.medoids).tolist(),
        "evaluations": res.evaluations,
        "best_so_far": None if res.best_so_far is None else np.asarray(res.best_so_far).tolist(),
        "seconds": float(res.seconds),
        "precompute_seconds": pre.timings if (method in ("sdps", "random_search", "cc_diagnostic")
                                              or method in DMEP_VARIANTS) else None,
        "method_config": res.config, "extra": res.extra, "meta": meta,
    }
    if ds.n <= LABELS_MAX_N:
        rec["labels"] = lab.tolist()
    return to_py(rec)


def run_task(dataset: str, method: str, seed, ctx: dict) -> dict:
    """Run one (dataset, method, seed), write its record atomically, return a one-line summary."""
    t0 = time.perf_counter()
    over = DMEP_VARIANTS[method][1] if method in DMEP_VARIANTS else {}
    ds, pre, fcfg = prep(dataset, ctx["defaults"], over)
    res = run_method(method, ds, pre, fcfg, seed, ctx["defaults"])
    meta = {"defaults_hash": ctx["dhash"], "git": ctx["git"], "code_tree": ctx["code_tree"],
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "sklearn": sklearn.__version__, "wall_seconds": time.perf_counter() - t0}
    rec = make_record(method, ds, pre, seed, res, meta)
    path = record_path(ctx["out"], dataset, method, seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1))
    tmp.replace(path)
    return {"dataset": dataset, "method": method, "seed": seed, "ari": rec["ari"], "k": rec["k"],
            "seconds": rec["meta"]["wall_seconds"]}


def _init_worker():
    sklearn.set_config(working_memory=256)      # MiB per chunk of the O(N^2) silhouette, keeps 4 workers inside RAM


def _work(job):
    dataset, method, seed, ctx = job
    try:
        return run_task(dataset, method, seed, ctx)
    except Exception:                           # noqa: BLE001 - report, write no record, carry on
        return {"dataset": dataset, "method": method, "seed": seed, "error": traceback.format_exc(limit=3)}


# ---- planning, reporting -------------------------------------------------------------------------------------
def plan(datasets, methods, seeds, out: Path, sizes: dict) -> tuple[list, int]:
    """Tasks still to run (largest dataset first, expensive methods first) and the number already done."""
    jobs, done = [], 0
    for d in sorted(datasets, key=lambda n: -sizes[n]):
        for m in sorted(methods, key=COST_ORDER.index):
            if m == "dmep_all_points" and sizes[d] > ALL_POINTS_MAX_N:
                continue
            for s in ([None] if m in DETERMINISTIC else seeds):
                if read_record(record_path(out, d, m, s)) is not None:
                    done += 1
                else:
                    jobs.append((d, m, s))
    return jobs, done


def report_times(out: Path, workers: int, n_seeds: int = 30) -> None:
    """Mean seconds per (dataset, method) from the records on disk, and a projection to n_seeds seeds."""
    rows, total = {}, 0.0
    for p in sorted(Path(out).glob("*/*.json")):
        r = read_record(p)
        if r is None:
            continue
        pre = r.get("precompute_seconds") or {}
        key = (r["dataset"], r["method"])
        rows.setdefault(key, []).append((r["seconds"], sum(pre.values())))
    print(f"{'dataset':14s} {'method':16s} {'n':>3s} {'mean s':>9s} {'projected s':>12s}")
    for (d, m), v in sorted(rows.items()):
        mean = float(np.mean([x[0] for x in v]))
        proj = mean * (1 if m in DETERMINISTIC else n_seeds)
        total += proj
        print(f"{d:14s} {m:16s} {len(v):3d} {mean:9.2f} {proj:12.0f}")
    print(f"\nprojected serial time for {n_seeds} seeds: {total / 3600:.2f} h; with {workers} workers about "
          f"{total / 3600 / max(workers, 1):.2f} h (optimistic: assumes perfect load balance; precompute, once per "
          f"dataset and worker, is not included).")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="+", default=data.names(), choices=data.names())
    ap.add_argument("--methods", nargs="+", default=MAIN_METHODS, choices=METHODS)
    ap.add_argument("--seeds", default="0-29")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--defaults", default=str(DEFAULT_YAML))
    ap.add_argument("--allow-dirty", action="store_true", help="run on a tree with uncommitted code (never for a record)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report-times", action="store_true")
    args = ap.parse_args(argv)

    out = Path(args.out)
    if args.report_times:
        report_times(out, args.workers)
        return 0
    defaults, dhash = load_defaults(args.defaults)
    git, ctree = git_state(), code_tree()
    if not args.dry_run and (git["dirty"] or ctree == "unknown") and not args.allow_dirty:
        print("REFUSED: the git tree has uncommitted code; commit first (results/ is excluded from this check).")
        return 3
    conflicts = scan_conflicts(out, ctree, dhash)
    if conflicts:
        print(f"REFUSED: {len(conflicts)} record(s) in {out} come from another code version or defaults, e.g. "
              f"{conflicts[0]}. Use a fresh --out directory or delete them; one directory must hold one code version.")
        return 4
    seeds = parse_seeds(args.seeds)
    sizes = {d: data.load(d).n for d in args.datasets}
    jobs, done = plan(args.datasets, args.methods, seeds, out, sizes)
    print(f"defaults {dhash}, code tree {ctree}, commit {git['commit'][:10]}{' (DIRTY)' if git['dirty'] else ''}: "
          f"{len(jobs) + done} tasks, {done} already done, {len(jobs)} to run, {args.workers} workers")
    if args.dry_run or not jobs:
        return 0
    ctx = {"defaults": defaults, "dhash": dhash, "git": git, "code_tree": ctree, "out": str(out)}
    work = [(d, m, s, ctx) for d, m, s in jobs]
    failed, t0 = [], time.perf_counter()
    if args.workers <= 1:
        _init_worker()
        it = map(_work, work)
        pool = None
    else:
        pool = Pool(processes=args.workers, initializer=_init_worker)
        it = pool.imap_unordered(_work, work, chunksize=1)
    for i, r in enumerate(it, 1):
        if "error" in r:
            failed.append(r)
            print(f"[{i}/{len(work)}] FAILED {r['dataset']} {r['method']} seed {r['seed']}\n{r['error']}", flush=True)
        else:
            print(f"[{i}/{len(work)}] {r['dataset']:13s} {r['method']:16s} seed {str(r['seed']):>4s}  k={r['k']:<3d} "
                  f"ARI={r['ari']:6.3f}  {r['seconds']:7.1f}s", flush=True)
    if pool is not None:
        pool.close()
        pool.join()
    print(f"\nfinished in {(time.perf_counter() - t0) / 60:.1f} min, {len(work) - len(failed)} ok, {len(failed)} failed")
    if failed:
        print("failed (no record written, the next run retries them):",
              sorted({(f['dataset'], f['method'], f['seed']) for f in failed}, key=str))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())