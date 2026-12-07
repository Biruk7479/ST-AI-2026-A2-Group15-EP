#!/usr/bin/env python
"""Extra baseline, added after the main run: DynMSC (Lenssen & Schubert 2024, `kmedoids` package).

DynMSC optimises the Medoid Silhouette directly with swap moves (FasterMSC) for every k in [2, k_max] and keeps the
k with the highest score, so it solves the same task as DM-EP (find the medoids and k, no labels). It needs a full
N x N dissimilarity matrix, which we give in two forms:

  dynmsc_euclid  Euclidean distances of the z-scored data: the method as it is normally used.
  dynmsc_geo     geodesic distances on DM-EP's own graph (K = 10, Fermat p = 2; unreachable pairs = 2 x the largest
                 finite distance, the rule of the pool table). Same distance as DM-EP, but every point may be a
                 medoid and there is no size penalty, so it isolates the search (exact swaps instead of EP) at the
                 price of N x N memory.

k_max and the z-scoring are those of DM-EP; random initial medoids come from the seed. Labels are used only after
the run, by run_all.make_record. The file is kept outside src/ and run_all.py on purpose: the code hash stored in
the 9,030 main records stays valid. Records go to results/runs_dynmsc/<dataset>/<method>_s<seed>.json and carry the
SHA-1 of this file. `seconds` includes building the distance matrix (as for FasterPAM).

    python experiments/dynmsc_baseline.py --workers 4              # 15 datasets x 2 methods x 30 seeds
    python experiments/dynmsc_baseline.py --datasets iris --seeds 0-1 --out /tmp/dyn   # quick check
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
import platform
import sys
import time
import traceback
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]

import run_all as ra                                     # noqa: E402  (prep, make_record, code_tree, read_record)
from baselines.common import MethodResult                # noqa: E402
from baselines.reference import pairwise_float32          # noqa: E402
from dmep import data                                     # noqa: E402
from gate import DEFAULT_YAML, load_defaults, parse_seeds  # noqa: E402

METHODS = ["dynmsc_euclid", "dynmsc_geo"]
DEFAULT_OUT = ROOT / "results" / "runs_dynmsc"
SCRIPT_SHA = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:12]


def geodesic_matrix(G) -> tuple[np.ndarray, float]:
    """All-pairs shortest-path distances on the (symmetric) graph G, float32; unreachable pairs = 2 x max finite."""
    from scipy.sparse.csgraph import dijkstra
    D = dijkstra(G, directed=False)
    fin = np.isfinite(D)
    lam = 2.0 * float(D[fin].max())
    D[~fin] = lam
    return D.astype(np.float32), lam


def distance_matrix(method: str, pre) -> tuple[np.ndarray, dict]:
    if method == "dynmsc_euclid":
        return pairwise_float32(pre.Z), {"distance": "euclidean"}
    if method == "dynmsc_geo":
        D, lam = geodesic_matrix(pre.G)
        return D, {"distance": "geodesic", "K": int(pre.K), "p": float(pre.p), "lam": lam}
    raise KeyError(method)


def run_dynmsc(method: str, D: np.ndarray, kmax: int, seed: int, matrix_seconds: float, info: dict) -> MethodResult:
    import kmedoids
    t0 = time.perf_counter()
    r = kmedoids.dynmsc(D, int(kmax), minimum_k=2, init="random", random_state=int(seed))
    sec = time.perf_counter() - t0 + matrix_seconds
    lab = np.asarray(r.labels, dtype=np.int64)
    return MethodResult(method, lab, int(r.bestk), sec, medoids=np.asarray(r.medoids, dtype=np.int64),
                        config={**info, "kmin": 2, "kmax": int(kmax), "init": "random", "seed": int(seed)},
                        extra={"medoid_silhouette": float(r.loss), "ms_by_k": np.asarray(r.losses).tolist(),
                               "k_range": np.asarray(r.rangek).tolist(), "matrix_seconds": matrix_seconds})


def run_group(job) -> list:
    """All seeds of one (dataset, method): the matrix is built once and its time is charged to every run."""
    dataset, method, seeds, ctx = job
    out = []
    try:
        ds, pre, fcfg = ra.prep(dataset, ctx["defaults"])
        t0 = time.perf_counter()
        D, info = distance_matrix(method, pre)
        tm = time.perf_counter() - t0
        for s in seeds:
            path = ra.record_path(ctx["out"], dataset, method, s)
            if ra.read_record(path) is not None:
                continue
            t1 = time.perf_counter()
            res = run_dynmsc(method, D, fcfg.kmax, s, tm, info)
            meta = {"defaults_hash": ctx["dhash"], "code_tree": ctx["code_tree"], "script": "experiments/dynmsc_baseline.py",
                    "script_sha1": SCRIPT_SHA, "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "python": platform.python_version(), "numpy": np.__version__,
                    "wall_seconds": time.perf_counter() - t1 + tm}
            rec = ra.make_record(method, ds, pre, s, res, meta)
            rec["precompute_seconds"] = {"distance_matrix": tm}
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(rec, indent=1))
            tmp.replace(path)
            out.append({"dataset": dataset, "method": method, "seed": s, "k": rec["k"], "ari": rec["ari"],
                        "seconds": rec["seconds"]})
        del D
    except Exception:                                    # noqa: BLE001 - report and carry on; no partial record
        out.append({"dataset": dataset, "method": method, "error": traceback.format_exc(limit=3)})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="+", default=data.names(), choices=data.names())
    ap.add_argument("--methods", nargs="+", default=METHODS, choices=METHODS)
    ap.add_argument("--seeds", default="0-29")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    defaults, dhash = load_defaults(str(DEFAULT_YAML))
    ctx = {"defaults": defaults, "dhash": dhash, "code_tree": ra.code_tree(), "out": str(args.out)}
    seeds = parse_seeds(args.seeds)
    sizes = {d: data.load(d).n for d in args.datasets}
    jobs = [(d, m, seeds, ctx) for d in sorted(args.datasets, key=lambda n: -sizes[n]) for m in args.methods]
    print(f"{len(jobs)} groups x {len(seeds)} seeds, {args.workers} workers, script {SCRIPT_SHA}", flush=True)
    failed, t0 = 0, time.perf_counter()
    with Pool(processes=max(1, args.workers), initializer=ra._init_worker, maxtasksperchild=1) as pool:
        for rows in pool.imap_unordered(run_group, jobs, chunksize=1):
            for r in rows:
                if "error" in r:
                    failed += 1
                    print(f"FAILED {r['dataset']} {r['method']}\n{r['error']}", flush=True)
                else:
                    print(f"{r['dataset']:13s} {r['method']:14s} seed {r['seed']:>2d}  k={r['k']:<3d} "
                          f"ARI={r['ari']:6.3f}  {r['seconds']:8.1f}s", flush=True)
    print(f"finished in {(time.perf_counter() - t0) / 60:.1f} min, {failed} failed groups", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
