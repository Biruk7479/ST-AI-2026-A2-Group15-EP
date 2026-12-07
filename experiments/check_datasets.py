#!/usr/bin/env python
"""Smoke test of every dataset through the frozen SDPS precompute (Task 4a). Not a gate, tunes nothing.

    python experiments/check_datasets.py                    # all datasets (downloads the UCI ones on first use)
    python experiments/check_datasets.py --names iris wine
    python experiments/check_datasets.py --skip-download    # synthetic + sklearn only

Prints N, d, k_true, duplicate rows, pool size, kNN-graph components and time. The components ARI uses the labels
for evaluation only. A dataset that fails to load is reported and skipped; the exit code is 1 if any failed.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sklearn.metrics import adjusted_rand_score          # noqa: E402

from dmep import data                                     # noqa: E402
from dmep.graph import components                         # noqa: E402
from dmep.pool import precompute                          # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--names", nargs="+", default=None)
    ap.add_argument("--skip-download", action="store_true")
    args = ap.parse_args(argv)
    todo = args.names or data.names()
    if args.skip_download:
        todo = [n for n in todo if n not in data.DOWNLOADS]
    print(f"{'name':14s} {'kind':9s} {'N':>6s} {'d':>3s} {'k':>3s} {'dups':>5s} {'pool':>5s} {'comp':>5s} {'compARI':>8s} {'sec':>6s}  source")
    failed = 0
    for name in todo:
        try:
            ds = data.load(name)
        except Exception as e:                           # noqa: BLE001
            print(f"{name:14s} FAILED to load: {e}")
            failed += 1
            continue
        t0 = time.perf_counter()
        pre = precompute(ds.X, K=10, p=2.0, m=None, drop_pct=15.0)
        n_comp, lab = components(pre.G)
        dups = ds.n - len(np.unique(ds.X, axis=0))
        print(f"{name:14s} {ds.kind:9s} {ds.n:6d} {ds.d:3d} {ds.k_true:3d} {dups:5d} {len(pre.C):5d} {n_comp:5d} "
              f"{adjusted_rand_score(ds.y, lab):8.3f} {time.perf_counter() - t0:6.1f}  {ds.source}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())