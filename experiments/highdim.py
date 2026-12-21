#!/usr/bin/env python
"""High-dimensional stress test (revision): does DM-EP keep its accuracy and its sub-quadratic cost when the
dimension D grows?

    python experiments/highdim.py quality --workers 6     # 3 shapes x D in {10,50,100,200}, N = 1,000, all methods, 30 seeds
    python experiments/highdim.py scaling                 # Moons-D, N = 2k..50k, D in {10,50,100,200}, fresh process per run

Data. Each set is a two-dimensional shape with known classes, lifted to D dimensions: the 2-D points are z-scored,
D - 2 extra coordinates of independent N(0, 0.05^2) noise are appended (the noise level of the 2-D Moons set), and
the result is rotated by a random orthogonal D x D matrix, so the structure is spread over all D features and no
feature can be dropped. The shapes are Moons (noise 0.05), Circles (factor 0.5, noise 0.05) and Blobs (three
Gaussian groups of unequal spread, the Blobs-mild design), N = 1,000 each. The data seed is fixed (1234) and the
rotation depends only on D, so every method sees the same data. Nothing was tuned on these sets: all methods run
with the frozen defaults of the main study.

Quality records go to results/runs_highdim/<set>/<method>_s<seed>.json (same format as results/runs);
scaling rows to results/highdim_scaling.csv. Labels are used only after a run, to score.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import hashlib
import json
import multiprocessing as mp
import platform
import resource
import sys
import time
import traceback
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]

import run_all as ra                                     # noqa: E402
import dynmsc_baseline as dyn                            # noqa: E402
from dmep import data                                    # noqa: E402
from gate import DEFAULT_YAML, git_state, load_defaults, parse_seeds  # noqa: E402
from sklearn.datasets import make_blobs, make_circles, make_moons     # noqa: E402

DIMS = [10, 50, 100, 200]
N_QUALITY = 1000
NOISE = 0.05
SHAPES = ["moons", "circles", "blobs"]
SCALING_SIZES = [2000, 5000, 10000, 20000, 50000]
SCALING_METHODS = ["dmep", "kmeanspp_true_k", "fasterpam_true_k"]
SCALING_MAX_N = {"fasterpam_true_k": 10000}            # N x N float32 matrix
QUALITY_OUT = ROOT / "results" / "runs_highdim"
SCALING_OUT = ROOT / "results" / "highdim_scaling.csv"
CACHE = ROOT / "data" / "cache"
SCRIPT_SHA = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:12]
FREE = ["dmep", "sdps", "random_search", "kmeanspp_ksel", "woa_ksel", "dbscan", "hdbscan"]
TRUEK = ["dmep_true_k", "kmeanspp_true_k", "fasterpam_true_k", "dpc_true_k", "woa_true_k", "spectral_true_k"]
QUALITY_METHODS = FREE + TRUEK + ["cc_diagnostic"]
DYN = ["dynmsc_euclid", "dynmsc_geo"]


def shape2d(shape: str, n: int):
    s = data.DATA_SEED
    if shape == "moons":
        return make_moons(n_samples=n, noise=0.05, random_state=s)
    if shape == "circles":
        return make_circles(n_samples=n, factor=0.5, noise=0.05, random_state=s)
    if shape == "blobs":                                # Blobs-mild design: two tight groups and one wide group
        sizes = [int(round(0.4 * n)), int(round(0.4 * n))]
        return make_blobs(n_samples=sizes + [n - sum(sizes)], centers=[[-6, 0], [6, 0], [0, 12]],
                          cluster_std=[0.5, 0.5, 1.5], random_state=s)
    raise KeyError(shape)


def lift(X2: np.ndarray, D: int) -> np.ndarray:
    """z-score the 2-D points, append D-2 noise coordinates N(0, NOISE^2), rotate by a random orthogonal matrix."""
    Z = (X2 - X2.mean(0)) / X2.std(0)
    rng = np.random.default_rng(data.DATA_SEED + D)
    X = np.hstack([Z, rng.normal(0.0, NOISE, (Z.shape[0], D - 2))])
    Q, R = np.linalg.qr(rng.normal(size=(D, D)))
    Q *= np.sign(np.diag(R))                            # Haar-distributed rotation
    return X @ Q


def set_name(shape: str, D: int) -> str:
    return f"{shape}_d{D}"


NAMES = [set_name(s, D) for s in SHAPES for D in DIMS]


def load_hd(name: str) -> data.Dataset:
    shape, d = name.rsplit("_d", 1)
    X2, y = shape2d(shape, N_QUALITY)
    return data.Dataset(name, lift(X2, int(d)), np.asarray(y, np.int64), "synthetic-highdim",
                        f"{shape} lifted to D={d} (experiments/highdim.py)")


_orig_load = data.load
data.load = lambda name: load_hd(name) if name in NAMES else _orig_load(name)   # used by run_all.prep


# ---- quality ---------------------------------------------------------------------------------------------------
def run_one(job) -> dict:
    dataset, method, seed, ctx = job
    try:
        t0 = time.perf_counter()
        ds, pre, fcfg = ra.prep(dataset, ctx["defaults"])
        res = ra.run_method(method, ds, pre, fcfg, seed, ctx["defaults"])
        meta = {"defaults_hash": ctx["dhash"], "git": ctx["git"], "code_tree": ctx["code_tree"],
                "script": "experiments/highdim.py", "script_sha1": SCRIPT_SHA,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "python": platform.python_version(), "numpy": np.__version__,
                "wall_seconds": time.perf_counter() - t0}
        rec = ra.make_record(method, ds, pre, seed, res, meta)
        path = ra.record_path(ctx["out"], dataset, method, seed)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, indent=1))
        tmp.replace(path)
        return {"dataset": dataset, "method": method, "seed": seed, "k": rec["k"], "ari": rec["ari"],
                "seconds": rec["seconds"]}
    except Exception:                                    # noqa: BLE001
        return {"dataset": dataset, "method": method, "seed": seed, "error": traceback.format_exc(limit=3)}


def run_dyn(job) -> list:
    dataset, method, seeds, ctx = job
    return dyn.run_group((dataset, method, seeds, ctx))


def quality(args) -> int:
    defaults, dhash = load_defaults(str(DEFAULT_YAML))
    ctx = {"defaults": defaults, "dhash": dhash, "git": git_state(), "code_tree": ra.code_tree(), "out": str(args.out)}
    seeds = parse_seeds(args.seeds)
    names = args.datasets or NAMES
    jobs, dyn_jobs = [], []
    for d in sorted(names, key=lambda n: -int(n.rsplit("_d", 1)[1])):
        for m in sorted(args.methods, key=ra.COST_ORDER.index):
            for s in ([None] if m in ra.DETERMINISTIC else seeds):
                if ra.read_record(ra.record_path(args.out, d, m, s)) is None:
                    jobs.append((d, m, s, ctx))
        for m in DYN:
            if args.with_dynmsc:
                dyn_jobs.append((d, m, seeds, ctx))
    print(f"{len(jobs)} runs + {len(dyn_jobs)} DynMSC groups, {args.workers} workers, script {SCRIPT_SHA}", flush=True)
    failed, t0 = 0, time.perf_counter()
    with Pool(processes=max(1, args.workers), initializer=ra._init_worker, maxtasksperchild=50) as pool:
        for rows in pool.imap_unordered(run_dyn, dyn_jobs, chunksize=1):
            for r in rows:
                if "error" in r:
                    failed += 1
                    print(f"FAILED {r['dataset']} {r['method']}\n{r['error']}", flush=True)
        print(f"DynMSC done after {(time.perf_counter() - t0) / 60:.1f} min", flush=True)
        for i, r in enumerate(pool.imap_unordered(run_one, jobs, chunksize=1), 1):
            if "error" in r:
                failed += 1
                print(f"[{i}/{len(jobs)}] FAILED {r['dataset']} {r['method']} {r['seed']}\n{r['error']}", flush=True)
            elif i % 50 == 0 or i == len(jobs):
                print(f"[{i}/{len(jobs)}] {r['dataset']:12s} {r['method']:16s} seed {str(r['seed']):>4s} "
                      f"k={r['k']:<3d} ARI={r['ari']:6.3f} {r['seconds']:7.1f}s  "
                      f"({(time.perf_counter() - t0) / 60:.1f} min)", flush=True)
    print(f"finished in {(time.perf_counter() - t0) / 60:.1f} min, {failed} failed", flush=True)
    return 1 if failed else 0


# ---- scaling ---------------------------------------------------------------------------------------------------
def scaling_path(D: int) -> Path:
    """Moons lifted to D dimensions, 50,000 points; the subsample of size N is its first N points (nested)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"highdim_moons_d{D}_n{max(SCALING_SIZES)}.npz"
    if not p.exists():
        X2, y = shape2d("moons", max(SCALING_SIZES))       # make_moons shuffles, so a prefix is a random subsample
        np.savez(p, X=lift(X2, D).astype(np.float64), y=np.asarray(y, np.int64))
    return p


def _rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _child(args, q):
    method, D, n, seed, path = args
    from dataclasses import replace
    from sklearn.metrics import adjusted_rand_score
    from baselines.adapters import run_dmep
    from baselines.kmeanspp import run_kmeanspp_true_k
    from baselines.reference import run_fasterpam_true_k
    from dmep.ep import EPConfig
    from dmep.fitness import FitnessConfig
    from dmep.graph import zscore
    from dmep.pool import precompute
    d = np.load(path)
    X, y = d["X"][:n], d["y"][:n]
    defaults, _ = load_defaults()
    base = _rss_mb()
    t0 = time.perf_counter()
    pre_s, knn_s, pool_s = 0.0, 0.0, 0.0
    if method == "dmep":
        g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
        pre = precompute(X, K=int(g["K"]), p=float(g["p"]), drop_pct=float(pl["drop_pct"]))
        pre_s = time.perf_counter() - t0
        knn_s, pool_s = float(pre.timings.get("knn_graph", 0.0)), float(pre.timings.get("pool_dijkstra", 0.0))
        fcfg = replace(FitnessConfig.from_N(n), kmin=int(fi["kmin"]), lam=float(fi["lam"]), eps=float(fi["eps"]))
        res = run_dmep(pre, fcfg, EPConfig.from_dict(defaults["ep"]), seed)
    elif method == "kmeanspp_true_k":
        res = run_kmeanspp_true_k(zscore(X), 2, seed)
    elif method == "fasterpam_true_k":
        res = run_fasterpam_true_k(zscore(X), 2, seed)
    else:
        raise KeyError(method)
    total = time.perf_counter() - t0
    q.put({"method": method, "D": D, "n": n, "seed": seed, "seconds": total, "precompute_seconds": pre_s,
           "search_seconds": total - pre_s, "knn_seconds": knn_s, "pool_seconds": pool_s, "peak_rss_mb": _rss_mb(), "base_rss_mb": base,
           "extra_rss_mb": _rss_mb() - base, "k": int(res.k), "ari": float(adjusted_rand_score(y, res.labels))})


def run_fresh(args) -> dict:
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=(args, q))
    p.start()
    p.join()
    if p.exitcode != 0:
        return {"error": f"exit code {p.exitcode}"}
    return q.get()


def scaling(args) -> int:
    out = Path(args.out_csv)
    fields = ["method", "D", "n", "seed", "seconds", "precompute_seconds", "search_seconds", "knn_seconds",
              "pool_seconds", "peak_rss_mb",
              "base_rss_mb", "extra_rss_mb", "k", "ari"]
    done = set()
    if out.exists():
        with out.open() as f:
            done = {(r["method"], int(r["D"]), int(r["n"]), int(r["seed"])) for r in csv.DictReader(f)}
    new = not out.exists()
    with out.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new:
            w.writeheader()
        for D in args.dims:
            path = scaling_path(D)
            for n in args.sizes:
                for m in args.methods:
                    if n > SCALING_MAX_N.get(m, 10 ** 9):
                        continue
                    for s in (args.seeds if m == "dmep" else args.seeds[:1]):
                        if (m, D, n, s) in done:
                            continue
                        r = run_fresh((m, D, n, s, str(path)))
                        if "error" in r:
                            print(f"FAILED {m} D={D} N={n} seed {s}: {r['error']}", flush=True)
                            continue
                        w.writerow({k: r[k] for k in fields})
                        f.flush()
                        print(f"{m:17s} D={D:3d} N={n:6d} seed {s}  {r['seconds']:8.2f}s  +{r['extra_rss_mb']:7.1f} MB"
                              f"  k={r['k']:<3d} ARI={r['ari']:.3f}", flush=True)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    q = sub.add_parser("quality")
    q.add_argument("--datasets", nargs="+", choices=NAMES)
    q.add_argument("--methods", nargs="+", default=QUALITY_METHODS, choices=QUALITY_METHODS)
    q.add_argument("--no-dynmsc", dest="with_dynmsc", action="store_false")
    q.add_argument("--seeds", default="0-29")
    q.add_argument("--out", default=str(QUALITY_OUT))
    q.add_argument("--workers", type=int, default=6)
    s = sub.add_parser("scaling")
    s.add_argument("--dims", nargs="+", type=int, default=DIMS)
    s.add_argument("--sizes", nargs="+", type=int, default=SCALING_SIZES)
    s.add_argument("--methods", nargs="+", default=SCALING_METHODS, choices=SCALING_METHODS)
    s.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    s.add_argument("--out-csv", default=str(SCALING_OUT))
    args = ap.parse_args(argv)
    return quality(args) if args.mode == "quality" else scaling(args)


if __name__ == "__main__":
    sys.exit(main())
