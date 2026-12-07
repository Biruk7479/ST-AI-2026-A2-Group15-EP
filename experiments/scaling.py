#!/usr/bin/env python
"""Scalability study (RQ4, property P4): run time and peak memory against N on nested Covertype subsamples.

    python experiments/scaling.py                      # N = 2k, 5k, 10k, 20k, 50k; seeds 0-2; results/scaling.csv

Covertype (UCI id 31, 581,012 points, 54 features, 7 classes) is downloaded once to data/raw/covertype.zip.
The subsample of size N is the first N points of one fixed random permutation (seed 0), so the sets are nested.
Every (method, N, seed) runs in a FRESH process, one at a time, on an otherwise idle machine, so the wall time is
not disturbed by other jobs and the peak resident memory (ru_maxrss) belongs to that run alone. The baseline RSS
(after imports and loading the subsample) is subtracted to give the memory the method itself needed.
Methods whose memory is quadratic are skipped where N x N float32 would exceed the cap (FasterPAM: N <= 10,000).
Labels are used only to score ARI after the run.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import gzip
import hashlib
import io
import multiprocessing as mp
import resource
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

URL = "https://archive.ics.uci.edu/static/public/31/covertype.zip"
RAW = ROOT / "data" / "raw" / "covertype.zip"
CACHE = ROOT / "data" / "cache"
SIZES = [2000, 5000, 10000, 20000, 50000]
METHODS = ["dmep", "sdps", "kmeanspp_true_k", "woa_true_k", "fasterpam_true_k", "dpc_true_k", "hdbscan",
           "spectral_true_k"]
DETERMINISTIC = {"dpc_true_k", "hdbscan"}
MAX_N = {"fasterpam_true_k": 10000, "spectral_true_k": 20000}
K_TRUE = 7


def load_covertype() -> tuple[np.ndarray, np.ndarray]:
    if not RAW.exists():
        RAW.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(URL, RAW)
    with zipfile.ZipFile(RAW) as z:
        name = [n for n in z.namelist() if n.endswith("covtype.data.gz")][0]
        raw = gzip.decompress(z.read(name))
    A = np.loadtxt(io.BytesIO(raw), delimiter=",", dtype=np.float64)
    return A[:, :-1], A[:, -1].astype(np.int64) - 1


def subsample_paths(sizes: list) -> dict:
    """Write the nested subsamples once (X standardised later by each method's own z-score) and return their paths."""
    CACHE.mkdir(parents=True, exist_ok=True)
    paths = {n: CACHE / f"covertype_{n}.npz" for n in sizes}
    if all(p.exists() for p in paths.values()):
        return paths
    X, y = load_covertype()
    perm = np.random.default_rng(0).permutation(X.shape[0])
    for n, p in paths.items():
        idx = perm[:n]
        np.savez(p, X=X[idx], y=y[idx])
    return paths


def _rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0      # Linux: KiB


def _child(args, q):
    method, n, seed, path = args
    import run_all
    from dataclasses import replace
    from sklearn.metrics import adjusted_rand_score
    from baselines.adapters import run_dmep, run_sdps
    from baselines.kmeanspp import run_kmeanspp_true_k
    from baselines.reference import run_dpc_true_k, run_fasterpam_true_k, run_hdbscan, run_spectral_true_k
    from baselines.woa_kmedoids import run_woa_true_k
    from dmep.ep import EPConfig
    from dmep.fitness import FitnessConfig
    from dmep.graph import zscore
    from dmep.pool import precompute
    from dmep.swarm import SwarmConfig
    from gate import load_defaults

    d = np.load(path)
    X, y = d["X"], d["y"]
    defaults, _ = load_defaults()
    base = _rss_mb()
    t0 = time.perf_counter()
    pre_s = 0.0
    if method in ("dmep", "sdps"):
        g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
        pre = precompute(X, K=int(g["K"]), p=float(g["p"]), drop_pct=float(pl["drop_pct"]))
        pre_s = time.perf_counter() - t0
        fcfg = replace(FitnessConfig.from_N(n), kmin=int(fi["kmin"]), lam=float(fi["lam"]), eps=float(fi["eps"]))
        if method == "dmep":
            res = run_dmep(pre, fcfg, EPConfig.from_dict(defaults["ep"]), seed)
        else:
            res = run_sdps(pre, fcfg, SwarmConfig.from_dict(defaults["swarm"]), seed)
    else:
        Z = zscore(X)
        if method == "kmeanspp_true_k":
            res = run_kmeanspp_true_k(Z, K_TRUE, seed)
        elif method == "woa_true_k":
            res = run_woa_true_k(Z, K_TRUE, seed, run_all.WOA_P, run_all.WOA_TMAX)
        elif method == "fasterpam_true_k":
            res = run_fasterpam_true_k(Z, K_TRUE, seed)
        elif method == "dpc_true_k":
            res = run_dpc_true_k(Z, K_TRUE)
        elif method == "hdbscan":
            res = run_hdbscan(Z)
        elif method == "spectral_true_k":
            res = run_spectral_true_k(Z, K_TRUE, seed)
        else:
            raise KeyError(method)
    total = time.perf_counter() - t0
    q.put({"method": method, "n": n, "seed": seed, "seconds": total, "precompute_seconds": pre_s,
           "search_seconds": total - pre_s, "peak_rss_mb": _rss_mb(), "base_rss_mb": base,
           "extra_rss_mb": _rss_mb() - base, "k": int(res.k), "ari": float(adjusted_rand_score(y, res.labels))})


def run_one(args) -> dict:
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=(args, q))
    p.start()
    p.join()
    if p.exitcode != 0:
        return {"method": args[0], "n": args[1], "seed": args[2], "error": f"exit code {p.exitcode}"}
    return q.get()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sizes", nargs="+", type=int, default=SIZES)
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2])
    ap.add_argument("--methods", nargs="+", default=METHODS, choices=METHODS)
    ap.add_argument("--out", default=str(ROOT / "results" / "scaling.csv"))
    args = ap.parse_args(argv)
    paths = subsample_paths(args.sizes)
    sha = hashlib.sha256(RAW.read_bytes()).hexdigest()
    print(f"covertype.zip sha256 {sha}")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        with out.open() as f:
            done = {(r["method"], int(r["n"]), int(r["seed"])) for r in csv.DictReader(f)}
    fields = ["method", "n", "seed", "seconds", "precompute_seconds", "search_seconds", "peak_rss_mb",
              "base_rss_mb", "extra_rss_mb", "k", "ari"]
    new = not out.exists()
    with out.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new:
            w.writeheader()
        for n in args.sizes:
            for m in args.methods:
                if n > MAX_N.get(m, 10 ** 9):
                    continue
                for s in ([0] if m in DETERMINISTIC else args.seeds):
                    if (m, n, s) in done:
                        continue
                    r = run_one((m, n, s, str(paths[n])))
                    if "error" in r:
                        print(f"FAILED {m} N={n} seed {s}: {r['error']}", flush=True)
                        continue
                    w.writerow({k: r[k] for k in fields})
                    f.flush()
                    print(f"{m:17s} N={n:6d} seed {s}  {r['seconds']:8.2f}s  +{r['extra_rss_mb']:7.1f} MB  "
                          f"k={r['k']:<3d} ARI={r['ari']:.3f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
