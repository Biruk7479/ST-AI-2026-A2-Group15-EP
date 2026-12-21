#!/usr/bin/env python
"""Is the search or the objective the limit? DM-EP and DynMSC on the same geodesic distances, scored by the same
plain Medoid Silhouette (MS).

DynMSC (experiments/dynmsc_baseline.py, method dynmsc_geo) maximises MS over all points and every k in [2, k_max]
with no size penalty and no density filter. Here DM-EP's final medoids (from its run records) are scored by MS on
the same full geodesic matrix that DynMSC used, so the two MS values are directly comparable. If DynMSC reaches a
higher MS and a lower ARI, the plain MS optimum is a worse clustering than the one DM-EP's penalised objective picks.

    python analysis/dynmsc_ms.py      # writes paper/tables/dynmsc.tex and results/tables/dynmsc_ms.csv

Needs the full N x N matrix of every dataset once (about 0.5 GB and 1 minute for Pendigits). Labels only score.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments"), str(ROOT / "analysis")]

import kmedoids                                           # noqa: E402
import run_all as ra                                      # noqa: E402
from dynmsc_baseline import geodesic_matrix               # noqa: E402
from gate import DEFAULT_YAML, load_defaults              # noqa: E402
from paper_results import PRETTY, write_tex               # noqa: E402

RUNS, DYN = ROOT / "results" / "runs", ROOT / "results" / "runs_dynmsc"
ORDER = ["iris", "wine", "seeds", "breast_cancer", "banknote", "digits", "pendigits", "blobs_convex", "blobs_mild",
         "blobs_hard", "moons", "moons_noisy", "circles", "circles_noisy", "spirals"]
SEEDS = range(30)


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datasets", nargs="+", default=ORDER, choices=ORDER, help="preview a subset (no files written)")
    args = ap.parse_args(argv)
    defaults, _ = load_defaults(str(DEFAULT_YAML))
    rows = []
    for d in args.datasets:
        _, pre, _ = ra.prep(d, defaults)
        D, _ = geodesic_matrix(pre.G)
        row = {"dataset": d}
        for tag, folder, method in (("dmep", RUNS.parent / "runs_v2", "dmep"), ("dyn", DYN, "dynmsc_geo")):
            ms, ari, kk, small = [], [], [], []
            for s in SEEDS:
                r = load(folder / d / f"{method}_s{s}.json")
                meds = np.asarray(r["medoid_data_indices"], dtype=np.int64)
                ms.append(float(kmedoids.medoid_silhouette(D, meds)[0]) if tag == "dmep"
                          else float(r["extra"]["medoid_silhouette"]))
                ari.append(r["ari"]); kk.append(r["k"]); small.append(min(r["cluster_sizes"]))
            row.update({f"ms_{tag}": float(np.median(ms)), f"ari_{tag}": float(np.median(ari)),
                        f"k_{tag}": float(np.median(kk)), f"min_{tag}": float(np.median(small)),
                        f"ms_{tag}_all": ms})
        row["dyn_ms_higher"] = int(sum(a > b + 1e-9 for a, b in zip(row["ms_dyn_all"], row["ms_dmep_all"])))
        rows.append(row)
        print(f"{d:14s} MS dmep {row['ms_dmep']:.3f} dyn {row['ms_dyn']:.3f} ({row['dyn_ms_higher']}/30 higher) | "
              f"ARI {row['ari_dmep']:.3f} {row['ari_dyn']:.3f} | k {row['k_dmep']:g} {row['k_dyn']:g} | "
              f"smallest {row['min_dmep']:g} {row['min_dyn']:g}", flush=True)
        del D
    if args.datasets != ORDER:
        return 0

    out = ROOT / "results" / "tables" / "dynmsc_ms.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    keys = [k for k in rows[0] if not k.endswith("_all")]
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows({k: r[k] for k in keys} for r in rows)

    lines = [r"\begin{table}[t]", r"\caption{The same score, optimised two ways. DynMSC$_g$ maximises the plain Medoid "
             r"Silhouette (MS) on DM-EP's geodesic distances over all points; DM-EP's final medoids are scored by the "
             r"same MS on the same distance matrix. Medians over 30 seeds; $n_{\min}$: size of the smallest cluster. "
             r"Where DynMSC$_g$ reaches a higher MS but a lower ARI, the plain MS optimum is a degenerate split, "
             r"which DM-EP's density filter and size penalty rule out.}\label{tab:dynmsc}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3.5pt}",
             r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule",
             r" & \multicolumn{2}{c}{MS} & \multicolumn{2}{c}{ARI} & \multicolumn{2}{c}{$k$} & "
             r"\multicolumn{2}{c}{$n_{\min}$} \\",
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(l){8-9}",
             r"Dataset & DM-EP & DynMSC$_g$ & DM-EP & DynMSC$_g$ & DM-EP & DynMSC$_g$ & DM-EP & DynMSC$_g$ \\",
             r"\midrule"]
    for r in rows:
        lines.append(f"{PRETTY[r['dataset']]} & {r['ms_dmep']:.3f} & {r['ms_dyn']:.3f} & {r['ari_dmep']:.3f} & "
                     f"{r['ari_dyn']:.3f} & {r['k_dmep']:g} & {r['k_dyn']:g} & {r['min_dmep']:g} & "
                     f"{r['min_dyn']:g} \\\\")
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(ROOT / "paper" / "tables" / "dynmsc.tex", lines)
    print(f"-> {out}, paper/tables/dynmsc.tex")
    return 0


if __name__ == "__main__":
    sys.exit(main())
