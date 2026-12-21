#!/usr/bin/env python
"""Tables and figure of the high-dimensional study (experiments/highdim.py), from its records only.

    python analysis/highdim_results.py     # paper/tables/highdim_{free,truek,scaling}.tex, paper/figures/highdim.pdf,
                                           # results/tables/highdim_summary.md

The tests are those of analysis/paper_results.py (Wilcoxon paired by seed with Holm across the sets, Friedman,
Nemenyi CD), applied to the twelve lifted sets.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import paper_results as pr                               # noqa: E402

RUNS = ROOT / "results" / "runs_highdim"
SCALING = ROOT / "results" / "highdim_scaling.csv"
SUMMARY = ROOT / "results" / "tables" / "highdim_summary.md"
DIMS = [10, 50, 100, 200]
SHAPES = [("moons", "Moons"), ("circles", "Circles"), ("blobs", "Blobs")]
SETS = [f"{s}_d{D}" for s, _ in SHAPES for D in DIMS]
for s, nice in SHAPES:
    for D in DIMS:
        pr.PRETTY[f"{s}_d{D}"] = f"{nice}, $D={D}$"


RUNS_V2 = RUNS.parent / "runs_highdim_v2"     # DM-EP and DM-EP_k with the phase-3 mutation rule (Section 3.5)


def load(runs: Path = RUNS):
    """Baselines from results/runs_highdim; DM-EP and DM-EP_k from results/runs_highdim_v2 (phase-3 rule)."""
    idx = defaultdict(dict)
    files = [p for p in sorted(Path(runs).glob("*/*.json")) if not p.name.startswith("dmep")]
    for p in files + sorted(RUNS_V2.glob("*/*.json")):
        try:
            r = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        r["legacy"] = False
        idx[(r["dataset"], r["method"])][r["seed"]] = r
    return idx


def time_by_dim(idx, methods):
    """Median wall time per run (s) at N = 1,000 for each D, over the three shapes and all seeds."""
    out = {}
    for m in methods:
        row = {}
        for D in DIMS:
            t = [pr.total_seconds(idx, f"{s}_d{D}", m) for s, _ in SHAPES]
            t = [x for x in t if x is not None]
            row[D] = float(np.median(np.concatenate(t))) if t else None
        out[m] = row
    return out


def scaling_table(path_tex: Path):
    if not SCALING.exists():
        return None
    rows = list(csv.DictReader(SCALING.open()))
    by = defaultdict(list)
    for r in rows:
        by[(r["method"], int(r["D"]), int(r["n"]))].append(r)
    sizes = sorted({k[2] for k in by})
    out, lines = {}, [r"\begin{table}[t]", r"\caption{Time against $N$ in high dimension: Moons lifted to $D$ "
                      r"dimensions, nested subsamples, one run at a time in a fresh process. DM-EP: median wall time "
                      r"(s) over three seeds and, at the largest $N$, the extra peak memory in brackets (MB). kNN: share of DM-EP's time "
                      r"spent on the neighbour search at the largest $N$. Slope: least-squares exponent $b$ of time "
                      r"$\propto N^{b}$ for DM-EP, K-Means++ and FasterPAM (the latter up to $N=10{,}000$, quadratic "
                      r"memory).}\label{tab:highdim_scaling}",
                      r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.6pt}",
                      r"\begin{tabular}{@{}r" + "r" * len(sizes) + "rrrr@{}}", r"\toprule",
                      r" & \multicolumn{" + str(len(sizes)) + r"}{c}{DM-EP} & & \multicolumn{3}{c}{slope $b$} \\",
                      r"\cmidrule(lr){2-" + str(1 + len(sizes)) + r"}\cmidrule(l){" + str(3 + len(sizes)) + "-"
                      + str(5 + len(sizes)) + "}",
                      "$D$ & " + " & ".join(f"$N={n // 1000}$k" for n in sizes)
                      + r" & kNN & DM-EP & K-Means++ & FasterPAM \\", r"\midrule"]
    for D in sorted({k[1] for k in by}):
        cells, slope = [], {}
        for n in sizes:
            v = by.get(("dmep", D, n))
            if v:                       # memory only at the largest N: below it the loaded 50k-point array
                t_ = np.median([float(x['seconds']) for x in v])          # (up to 80 MB) hides the method's own
                cells.append(f"{t_:.1f}" + (f" ({np.median([float(x['extra_rss_mb']) for x in v]):.0f})"
                                            if n == max(sizes) else ""))
            else:
                cells.append("--")
        for m in ("dmep", "kmeanspp_true_k", "fasterpam_true_k"):
            pts = [(n, np.median([float(x["seconds"]) for x in by[(m, D, n)]])) for n in sizes if (m, D, n) in by]
            if len(pts) >= 3:
                slope[m] = float(np.polyfit(np.log([p[0] for p in pts]), np.log([p[1] for p in pts]), 1)[0])
        big = max(n for n in sizes if ("dmep", D, n) in by)
        v = by[("dmep", D, big)]
        share = float(np.median([float(x["knn_seconds"]) / float(x["seconds"]) for x in v])) if v and "knn_seconds" in v[0] else None
        out[D] = {"slope": slope, "knn_share_at_max_n": share, "max_n": big,
                  "dmep": {n: (float(np.median([float(x['seconds']) for x in by[('dmep', D, n)]])),
                               float(np.median([float(x['extra_rss_mb']) for x in by[('dmep', D, n)]])),
                               float(np.median([float(x['ari']) for x in by[('dmep', D, n)]])))
                           for n in sizes if ("dmep", D, n) in by}}
        share_s = "--" if share is None else f"{100 * share:.0f}" + r"\%"
        lines.append(f"{D} & " + " & ".join(cells) + f" & {share_s} & "
                     + " & ".join(pr.fmt(slope.get(m), 2) for m in ("dmep", "kmeanspp_true_k", "fasterpam_true_k"))
                     + r" \\")
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    pr.write_tex(path_tex, lines)
    return out


def figure(idx, scal):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "figure.dpi": 150})
    ms = [("dmep", "#1f4e9c", 2.2), ("dynmsc_geo", "#60a5fa", 1.0), ("hdbscan", "#15803d", 1.0),
          ("dbscan", "#b91c1c", 1.0), ("kmeanspp_ksel", "#6b7280", 1.0), ("dynmsc_euclid", "#a855f7", 1.0),
          ("spectral_true_k", "#d97706", 1.0)]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.35), gridspec_kw={"width_ratios": [1, 1, 1, 1.15]})
    for ax, (s, nice) in zip(axes[:3], SHAPES):
        for m, c, lw in ms:
            y = [pr.med(pr.vals(idx, f"{s}_d{D}", m)) for D in DIMS]
            lab = pr.NAME[m].replace("$_k$", " (true $k$)")
            ax.plot(DIMS, y, marker="o", ms=3, lw=lw, color=c, label=lab, ls="--" if m == "spectral_true_k" else "-")
        ax.set_xscale("log"); ax.set_xticks(DIMS); ax.set_xticklabels([str(d) for d in DIMS]); ax.minorticks_off()
        ax.set_ylim(-0.05, 1.05); ax.set_title(nice, fontsize=7.5); ax.set_xlabel("dimension $D$")
        ax.grid(alpha=0.3, lw=0.5)
    axes[0].set_ylabel("median ARI ($N=1{,}000$)")
    h, l = axes[0].get_legend_handles_labels()
    ax = axes[3]
    if scal:
        for D, c in zip(sorted(scal), ["#bfdbfe", "#60a5fa", "#2563eb", "#1e3a8a"]):
            pts = sorted(scal[D]["dmep"].items())
            ax.loglog([p[0] for p in pts], [p[1][0] for p in pts], marker="o", ms=3, lw=1.4, color=c,
                      label=f"DM-EP, $D={D}$")
        rows = list(csv.DictReader(SCALING.open()))
        fp = defaultdict(list)
        for r in rows:
            if r["method"] == "fasterpam_true_k" and int(r["D"]) == max(scal):
                fp[int(r["n"])].append(float(r["seconds"]))
        if fp:
            ns = sorted(fp)
            ax.loglog(ns, [np.median(fp[n]) for n in ns], marker="s", ms=3, lw=1.0, color="k", ls=":",
                      label=f"FasterPAM, $D={max(scal)}$")
        ticks = [2000, 5000, 10000, 20000, 50000]
        ax.set_xticks(ticks); ax.set_xticklabels([f"{t // 1000}k" for t in ticks]); ax.minorticks_off()
        ax.set_xlabel("$N$"); ax.set_ylabel("wall time (s)"); ax.grid(alpha=0.3, lw=0.5)
        ax.set_title("time against $N$ (Moons)", fontsize=7.5)
        ax.legend(frameon=False, fontsize=5.4, loc="upper left", handlelength=1.6, labelspacing=0.25)
    fig.legend(h, l, loc="lower center", ncol=7, frameon=False, fontsize=6.2)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(pr.FIG / "highdim.pdf"); fig.savefig(pr.FIG / "highdim.svg"); plt.close(fig)


def main() -> int:
    idx = load()
    sets = [d for d in SETS if (d, "dmep") in idx]
    out = {"sets": sets, "n_records": sum(len(v) for v in idx.values())}
    out["ari_free"] = pr.quality_table(
        idx, sets, pr.FREE, "dmep", "ari",
        r"High-dimensional study, methods \emph{not} told $k$: median ARI over 30 seeds on three shapes lifted to $D$ "
        r"dimensions ($N=1{,}000$). Markers, W/T/L and ranks as in Table~\ref{tab:ari_free}. \textit{Components}: "
        r"connected components of the kNN graph (diagnostic).", "tab:highdim_free", pr.TAB / "highdim_free.tex",
        diag="cc_diagnostic")
    out["ari_truek"] = pr.quality_table(
        idx, sets, pr.TRUEK, "dmep_true_k", "ari",
        r"High-dimensional study, methods told the true $k$: median ARI over 30 seeds.", "tab:highdim_truek",
        pr.TAB / "highdim_truek.tex")
    out["nmi_free"] = pr.quality_table(idx, sets, pr.FREE, "dmep", "nmi", "NMI, high-dimensional, not told k.",
                                       "tab:highdim_nmi_free", Path("/dev/null"))
    out["time_by_dim"] = time_by_dim(idx, pr.FREE + pr.TRUEK)
    out["scaling"] = scaling_table(pr.TAB / "highdim_scaling.tex")
    figure(idx, out["scaling"])
    SUMMARY.write_text("```json\n" + json.dumps(out, indent=1, default=str) + "\n```\n")
    print(f"{out['n_records']} records, {len(sets)} sets -> {pr.TAB}, {pr.FIG}, {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
