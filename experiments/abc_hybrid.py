#!/usr/bin/env python
"""Optional ABC hybrid (revision): does spending part of DM-EP's budget on Artificial-Bee-Colony 1-hop moves speed up
convergence on large data (N > 50,000)?

    python experiments/abc_hybrid.py                     # 3 sets x N = 60,000, seeds 0-29, results/runs_abc/
    python experiments/abc_hybrid.py --seeds 0-4 --n 5000   # quick check

Variants, on the same precomputed graph, pool and table T and with the same budget of 3,030 evaluations:
    dmep      DM-EP as proposed (Schwefel two-factor step size, sigma-dependent swap count)
    dmep_abc  the same, but in every generation 6 of the 30 evaluations (abc_frac = 0.2) are ABC onlooker moves:
              a parent picked by rank moves one medoid to one of its 10 nearest pool neighbours (1-hop on the pool
              kNN graph) and keeps the move only if f improves (src/dmep/ep.py, bee_move).
Both record the best f after every generation (30 evaluations), so convergence can be compared at equal cost.

Sets (all N = 60,000; labels only for ARI after the run):
    moons_60k       2-D two moons, noise 0.05 (a curved planar manifold)
    moons_d50_60k   the same moons lifted to D = 50 as in experiments/highdim.py (noise 0.05, random rotation)
    covertype_60k   the first 60,000 points of the fixed Covertype permutation of experiments/scaling.py (d = 54)
The precompute is deterministic, so it is done once per set and shared by the worker processes (fork).
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import multiprocessing as mp
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from sklearn.metrics import adjusted_rand_score  # noqa: E402

from dmep.ep import EPConfig, run_ep  # noqa: E402
from dmep.fitness import FitnessConfig, assign  # noqa: E402
from dmep.pool import precompute  # noqa: E402
from gate import load_defaults, parse_seeds  # noqa: E402

OUT = ROOT / "results" / "runs_abc"
SETS = ["moons_60k", "moons_d50_60k", "covertype_60k"]
VARIANTS = {"dmep": {}, "dmep_abc": {"abc_frac": 0.2}}
_PRE: dict = {}


def load_set(name: str, n: int):
    """X, y of a large set. n replaces the default 60,000 (for quick checks)."""
    import highdim                                                    # noqa: E402 - generators of the D study
    if name.startswith("moons"):
        X2, y = highdim.shape2d("moons", n)
        X = X2 if name == "moons_60k" else highdim.lift(X2, 50)
        return np.asarray(X, np.float64), np.asarray(y, np.int64)
    if name == "covertype_60k":
        return covertype_subset(n)
    raise KeyError(name)


def covertype_subset(n: int):
    """The first n points of the scaling study's fixed permutation (seed 0 over all 581,012 rows), parsed line by line
    so that only the n selected rows are ever held in memory; cached in data/cache/covertype_<n>.npz."""
    import gzip
    import io
    import zipfile
    cache = ROOT / "data" / "cache" / f"covertype_{n}.npz"
    if cache.exists():
        d = np.load(cache)
        return d["X"], d["y"]
    total = 581012
    perm = np.random.default_rng(0).permutation(total)[:n]
    want = {int(i): r for r, i in enumerate(perm)}
    X = np.empty((n, 54)); y = np.empty(n, np.int64)
    with zipfile.ZipFile(ROOT / "data" / "raw" / "covertype.zip") as z:
        name = [m for m in z.namelist() if m.endswith("covtype.data.gz")][0]
        with z.open(name) as fz, gzip.open(fz) as g:
            for i, line in enumerate(io.TextIOWrapper(g)):
                r = want.get(i)
                if r is not None:
                    v = np.array(line.split(","), dtype=np.float64)
                    X[r], y[r] = v[:-1], int(v[-1]) - 1
            if i + 1 != total:
                raise RuntimeError(f"covertype has {i + 1} rows, expected {total}")
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, X=X, y=y)
    return X, y


def _job(job):
    name, variant, seed, out = job
    pre, fcfg, y, ep = _PRE[name]
    ecfg = replace(ep, **VARIANTS[variant])
    res = run_ep(pre.T, pre.C, pre.rho[pre.C], fcfg, ecfg, seed)
    _, lab = assign(pre.T, res.S)
    rec = {"dataset": name, "method": variant, "seed": seed, "n": int(y.size), "k": int(res.k), "f": float(res.f),
           "ari": float(adjusted_rand_score(y, lab)), "seconds": float(res.seconds),
           "evaluations": int(res.evaluations), "best_so_far": res.best_so_far.tolist(), "config": res.config,
           "precompute_seconds": pre.timings}
    path = Path(out) / name / f"{variant}_s{seed}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.replace(path)
    return name, variant, seed, rec["f"], rec["ari"], rec["seconds"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sets", nargs="+", default=SETS, choices=SETS)
    ap.add_argument("--seeds", default="0-29")
    ap.add_argument("--n", type=int, default=60000)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    defaults, _ = load_defaults()
    g, pl, fi = defaults["graph"], defaults["pool"], defaults["fitness"]
    seeds = parse_seeds(args.seeds)
    for name in args.sets:
        jobs = [(name, v, s, args.out) for s in seeds for v in VARIANTS
                if not (Path(args.out) / name / f"{v}_s{s}.json").exists()]
        if not jobs:
            print(f"{name}: all done", flush=True)
            continue
        X, y = load_set(name, args.n)
        t0 = time.perf_counter()
        pre = precompute(X, K=int(g["K"]), p=float(g["p"]), drop_pct=float(pl["drop_pct"]))
        fcfg = replace(FitnessConfig.from_N(X.shape[0]), kmin=int(fi["kmin"]), lam=float(fi["lam"]),
                       eps=float(fi["eps"]))
        _PRE[name] = (pre, fcfg, y, EPConfig.from_dict(defaults["ep"]))
        print(f"{name}: N={X.shape[0]} d={X.shape[1]} pool m={pre.C.size}, precompute "
              f"{time.perf_counter() - t0:.1f}s, {len(jobs)} runs", flush=True)
        with mp.get_context("fork").Pool(args.workers) as pool:
            for i, (d, v, s, f, ari, sec) in enumerate(pool.imap_unordered(_job, jobs), 1):
                print(f"[{i}/{len(jobs)}] {d} {v:9s} seed {s:2d}  f={f:.5f}  ARI={ari:.3f}  {sec:.1f}s", flush=True)
        _PRE.pop(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
