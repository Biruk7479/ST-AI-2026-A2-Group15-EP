#!/usr/bin/env python
"""Report-only diagnostics (DESIGN.md C17, C19). Nothing here is a gate and nothing here tunes a default.

    python experiments/diagnostics.py --require-clean          # coverage + convex control, data seeds 0-9
    python experiments/diagnostics.py --which coverage --seeds 0-3

coverage: pool points inside the sparse cluster of the varied-density blobs (hard and mild); flagged if fewer than 5.
convex:   on the convex blobs, median ARI of SDPS over 30 swarm seeds vs median ARI of K-Means++ (true k, n_init=10)
          over 30 seeds; flagged if SDPS is lower by more than 0.05. K-Means++ with the silhouette-selected k
          (k in [2, min(kmax, 15)], the section 9 range; one run, random_state = data seed) is reported alongside.
Labels are used only to score (ARI) and to count pool points per class, after the pool and the searches exist.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gate  # noqa: E402  (also puts src/ on sys.path)

from sklearn.cluster import KMeans                                   # noqa: E402
from sklearn.datasets import make_blobs                              # noqa: E402
from sklearn.metrics import adjusted_rand_score, silhouette_score   # noqa: E402

from dmep.fitness import FitnessConfig, assign                       # noqa: E402
from dmep.pool import precompute                                     # noqa: E402
from dmep.swarm import SwarmConfig, run_swarm                        # noqa: E402

SPARSE_LABEL = 2            # third centre of the varied-density blobs
FLAG_POOL_MIN = 5
FLAG_ARI_GAP = 0.05
CENTERS_VARIED = [[-6, 0], [6, 0], [0, 12]]
VARIANTS = {"hard": {"sizes": [225, 225, 50], "std": [0.5, 0.5, 2.5]},
            "mild": {"sizes": [200, 200, 100], "std": [0.5, 0.5, 1.5]}}
DEFAULT_OUT = gate.ROOT / "results" / "gate" / "diagnostics"


def make_varied(variant: str, seed: int):
    """Varied-density blobs (C17). Label 2 is the sparse cluster. O(N)."""
    v = VARIANTS[variant]
    return make_blobs(n_samples=v["sizes"], centers=CENTERS_VARIED, cluster_std=v["std"], random_state=seed)


def make_convex(seed: int):
    """Convex control (C17): three well-separated blobs, N = 500. O(N)."""
    return make_blobs(n_samples=500, centers=[[-6, -4], [6, -4], [0, 7]], cluster_std=1.0, random_state=seed)


def prepare(X, defaults):
    """Pool, geodesic table and fitness config from the frozen defaults, exactly as gate.make_cell does."""
    g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
    m = None if pl["m"] == "auto" else int(pl["m"])
    pre = precompute(X, K=int(g["K"]), p=float(g["p"]), m=m, drop_pct=float(pl["drop_pct"]))
    cfg = replace(FitnessConfig.from_N(len(X)), kmin=int(fi["kmin"]), lam=float(fi["lam"]), eps=float(fi["eps"]))
    return pre, cfg


def pool_coverage(seeds, defaults) -> list:
    """How many pool points fall in the sparse cluster, per variant and data seed. Evaluation only. O(precompute)."""
    rows = []
    for variant in VARIANTS:
        for s in seeds:
            X, y = make_varied(variant, s)
            pre, _ = prepare(X, defaults)
            per = {int(c): int(np.sum(y[pre.C] == c)) for c in np.unique(y)}
            rows.append({"variant": variant, "data_seed": int(s), "pool_size": int(len(pre.C)), "pool_per_class": per,
                         "sparse_in_pool": per[SPARSE_LABEL], "flag": bool(per[SPARSE_LABEL] < FLAG_POOL_MIN)})
    return rows


def convex_control(seeds, runs, defaults, scfg=None) -> list:
    """SDPS vs K-Means++ on the convex blobs, per data seed. Both are scored by ARI against the true labels.

    K-Means++ runs on the same embedding Z that G1 uses. Cost per data seed: `runs` swarm runs plus
    `runs` + 14 K-Means fits. O(runs * Tmax * P * (m + N k)).
    """
    scfg = scfg or SwarmConfig.from_dict(defaults["swarm"])
    rows = []
    for s in seeds:
        X, y = make_convex(s)
        pre, cfg = prepare(X, defaults)
        sd_ari, sd_k = [], []
        for r in range(runs):
            res = run_swarm(pre.T, cfg, scfg, r)
            _, lab = assign(pre.T, res.S)
            sd_ari.append(float(adjusted_rand_score(y, lab)))
            sd_k.append(int(res.k))
        km_ari = [float(adjusted_rand_score(y, KMeans(n_clusters=3, init="k-means++", n_init=10, random_state=r).fit_predict(pre.Z)))
                  for r in range(runs)]
        sil = {}
        for k in range(2, min(cfg.kmax, gate.KSEL_SEC9_CAP) + 1):
            lab = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=s).fit_predict(pre.Z)
            sil[k] = (float(silhouette_score(pre.Z, lab)), float(adjusted_rand_score(y, lab)))
        k_sel = max(sil, key=lambda k: (sil[k][0], -k))
        med_sd, med_km = float(np.median(sd_ari)), float(np.median(km_ari))
        rows.append({"data_seed": int(s), "runs": int(runs), "sdps_ari": sd_ari, "sdps_k": sd_k,
                     "sdps_median_ari": med_sd, "sdps_median_k": float(np.median(sd_k)),
                     "kmeans_true_k_ari": km_ari, "kmeans_true_k_median_ari": med_km,
                     "kmeans_silhouette_k": int(k_sel), "kmeans_silhouette_ari": sil[k_sel][1],
                     "difference": med_sd - med_km, "flag": bool(med_sd < med_km - FLAG_ARI_GAP)})
    return rows


def write_summary(out: Path) -> str:
    """Rebuild diagnostics_summary.md from whichever of coverage.json / convex.json exist."""
    lines = ["# Diagnostics (report only; DESIGN.md C17, C19)", ""]
    data = {k: json.loads((out / f"{k}.json").read_text()) for k in ("coverage", "convex") if (out / f"{k}.json").exists()}
    for k, d in data.items():
        m = d["meta"]
        lines.append(f"- {k}: commit {m['git']['commit'][:10]} {'UNCOMMITTED CHANGES' if m['git']['dirty'] else 'clean'}, "
                     f"defaults {m['defaults_hash']}, {m['timestamp']}")
    if "coverage" in data:
        rows = data["coverage"]["rows"]
        lines += ["", "## Pool coverage of the sparse cluster (flag = fewer than 5 pool points)", ""]
        for variant in VARIANTS:
            vr = [r for r in rows if r["variant"] == variant]
            lines.append(f"- {variant}: flagged {sum(r['flag'] for r in vr)}/{len(vr)} data seeds")
        lines += ["", "| variant | data seed | pool size | pool per class | sparse in pool | flag |", "|---|---|---|---|---|---|"]
        lines += [f"| {r['variant']} | {r['data_seed']} | {r['pool_size']} | {r['pool_per_class']} | {r['sparse_in_pool']} | {r['flag']} |" for r in rows]
    if "convex" in data:
        rows = data["convex"]["rows"]
        lines += ["", "## Convex control (flag = SDPS median ARI below K-Means++ true-k median ARI by more than 0.05)", "",
                  f"- flagged {sum(r['flag'] for r in rows)}/{len(rows)} data seeds", "",
                  "| data seed | SDPS median ARI | K-Means++ true-k median ARI | difference | flag | SDPS median k | K-Means++ silhouette k / ARI |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| {r['data_seed']} | {r['sdps_median_ari']:.4f} | {r['kmeans_true_k_median_ari']:.4f} | {r['difference']:+.4f} | "
                  f"{r['flag']} | {r['sdps_median_k']} | {r['kmeans_silhouette_k']} / {r['kmeans_silhouette_ari']:.4f} |" for r in rows]
    text = "\n".join(lines) + "\n"
    (out / "diagnostics_summary.md").write_text(text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--which", choices=["coverage", "convex", "all"], default="all")
    ap.add_argument("--seeds", default="0-9")
    ap.add_argument("--runs", type=int, default=30)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--defaults", default=str(gate.DEFAULT_YAML))
    ap.add_argument("--require-clean", action="store_true")
    args = ap.parse_args(argv)
    git = gate.git_state()
    if git["dirty"]:
        if args.require_clean:
            print("REFUSED: the git tree has uncommitted changes; commit the code first (--require-clean).")
            return 3
        print("WARNING: the git tree has uncommitted changes; commit before the run that becomes the record.\n")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    defaults, dhash = gate.load_defaults(args.defaults)
    seeds = gate.parse_seeds(args.seeds)
    for kind in ("coverage", "convex"):
        if args.which not in (kind, "all"):
            continue
        t0 = time.perf_counter()
        rows = pool_coverage(seeds, defaults) if kind == "coverage" else convex_control(seeds, args.runs, defaults)
        meta = {"git": git, "defaults_hash": dhash, "seeds": seeds, "seconds": time.perf_counter() - t0,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        (out / f"{kind}.json").write_text(json.dumps(gate.to_py({"kind": kind, "meta": meta, "rows": rows}), indent=1))
        print(f"{kind}: {len(rows)} rows ({meta['seconds']:.1f}s)", flush=True)
    print()
    print(write_summary(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())