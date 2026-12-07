#!/usr/bin/env python
"""Reproducibility cross-check: compare the records of this run with an earlier run of the same methods made on
another machine with older library versions (Python 3.10, NumPy 2.2, scikit-learn 1.7).

    python analysis/crosscheck_legacy.py /path/to/old/results/runs

For every (dataset, method, seed) present in both, it reports whether k, ARI and the hash of the label vector are
identical. Methods whose code did not change between the two runs: sdps, random_search, kmeanspp_true_k,
kmeanspp_ksel, woa_true_k, woa_ksel, dbscan, cc_diagnostic.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["sdps", "random_search", "kmeanspp_true_k", "kmeanspp_ksel", "woa_true_k", "woa_ksel", "dbscan",
           "cc_diagnostic"]


def main(old: str) -> int:
    new_dir, old_dir = ROOT / "results" / "runs", Path(old)
    stats = defaultdict(lambda: [0, 0])
    diffs = []
    for p in sorted(new_dir.glob("*/*.json")):
        r = json.loads(p.read_text())
        if r["method"] not in METHODS:
            continue
        q = old_dir / p.parent.name / p.name
        if not q.exists():
            continue
        o = json.loads(q.read_text())
        same = r["labels_hash"] == o["labels_hash"] and r["k"] == o["k"]
        stats[r["method"]][0] += 1
        stats[r["method"]][1] += int(same)
        if not same:
            diffs.append((r["dataset"], r["method"], r["seed"], o["k"], r["k"], round(o["ari"], 4), round(r["ari"], 4)))
    tot = sum(v[0] for v in stats.values())
    ok = sum(v[1] for v in stats.values())
    for m in METHODS:
        if m in stats:
            print(f"{m:16s} {stats[m][1]:4d}/{stats[m][0]:4d} identical")
    print(f"TOTAL {ok}/{tot} identical")
    for d in diffs[:40]:
        print("differs:", d)
    out = ROOT / "results" / "tables" / "crosscheck_legacy.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"per_method": {m: v for m, v in stats.items()}, "identical": ok, "compared": tot,
                               "differences": diffs}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
