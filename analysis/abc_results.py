#!/usr/bin/env python
"""Table and figure of the optional ABC hybrid test (experiments/abc_hybrid.py, results/runs_abc).

Per large set, DM-EP and DM-EP+ABC are paired by seed (same precompute, same budget, same seeds). Both spend 30
evaluations per generation, so generation t means the same cost for both. Reported, with two-sided Wilcoxon
signed-rank tests paired by seed and Holm-adjusted across the sets for each quantity:
  * f after 10%, 25% and 50% of the budget and at the end (lower is better);
  * evaluations to reach the target f_T = the worse of the two final values of that seed (both runs reach it);
  * ARI, k and search time (medians).
Writes paper/tables/abc.tex, paper/figures/abc.pdf/.svg and results/tables/abc_summary.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paper_results import FIG, TAB, fmt_p, holm, wilcoxon_p, write_tex  # noqa: E402

RUNS = ROOT / "results" / "runs_abc"
SETS = {"moons_60k": "Moons", "moons_d50_60k": "Moons, $D=50$", "covertype_60k": "Covertype"}
CHECK = {"10": 10, "25": 25, "50": 50}            # generation index = % of the 100 generations
MU = 30


def load():
    out = {}
    for d in SETS:
        recs = {}
        for p in sorted((RUNS / d).glob("*.json")):
            r = json.loads(p.read_text())
            recs.setdefault(r["method"], {})[r["seed"]] = r
        seeds = sorted(set(recs.get("dmep", {})) & set(recs.get("dmep_abc", {})))
        if seeds:
            out[d] = (seeds, recs)
    return out


def evals_to(curve, target):
    hit = np.flatnonzero(np.asarray(curve) <= target + 1e-12)
    return MU * (int(hit[0]) + 1) if hit.size else np.nan     # generation t costs MU * (t + 1) evaluations


def main() -> int:
    data = load()
    res, pr = {}, {}
    for d, (seeds, recs) in data.items():
        A = [recs["dmep"][s] for s in seeds]
        B = [recs["dmep_abc"][s] for s in seeds]
        ca = np.array([r["best_so_far"] for r in A]); cb = np.array([r["best_so_far"] for r in B])
        r = {"n": int(A[0]["n"]), "seeds": len(seeds)}
        for key, g in CHECK.items():
            r[f"f{key}"] = (float(np.median(ca[:, g])), float(np.median(cb[:, g])))
            pr.setdefault(f"f{key}", {})[d] = wilcoxon_p(ca[:, g], cb[:, g])
        fa, fb = ca[:, -1], cb[:, -1]
        r["f100"] = (float(np.median(fa)), float(np.median(fb)))
        pr.setdefault("f100", {})[d] = wilcoxon_p(fa, fb)
        tgt = np.maximum(fa, fb)
        ea = np.array([evals_to(c, t) for c, t in zip(ca, tgt)]); eb = np.array([evals_to(c, t) for c, t in zip(cb, tgt)])
        r["evals"] = (float(np.median(ea)), float(np.median(eb)))
        r["abc_faster_seeds"] = int((eb < ea).sum()); r["abc_slower_seeds"] = int((eb > ea).sum())
        pr.setdefault("evals", {})[d] = wilcoxon_p(ea, eb)
        r["ari"] = (float(np.median([x["ari"] for x in A])), float(np.median([x["ari"] for x in B])))
        r["k"] = (float(np.median([x["k"] for x in A])), float(np.median([x["k"] for x in B])))
        r["seconds"] = (float(np.median([x["seconds"] for x in A])), float(np.median([x["seconds"] for x in B])))
        r["abc_better_final"] = int((fb < fa - 1e-12).sum()); r["abc_worse_final"] = int((fb > fa + 1e-12).sum())
        r["curves"] = (ca, cb)
        res[d] = r
    padj = {key: holm(v) for key, v in pr.items()}

    def cell(d, key, nd=4):
        a, b = res[d][key]
        return f"{a:.{nd}f} & {b:.{nd}f} & {fmt_p(padj[key][d])}"

    rows = []
    for d in res:
        r = res[d]
        rows.append(SETS[d] + f" & {r['n']:,}".replace(",", "{,}") + " & " + " & ".join(
            cell(d, f"f{k}") for k in ("25", "50", "100")) + f" & {r['evals'][0]:.0f} & {r['evals'][1]:.0f} & "
            f"{fmt_p(padj['evals'][d])} & {r['ari'][0]:.3f} & {r['ari'][1]:.3f} \\\\")
    L = [r"\begin{table}[t]",
         r"\caption{Optional ABC hybrid on large data ($N=60{,}000$, 30 seeds paired, same precompute and the same "
         r"budget of 3{,}030 evaluations). DM-EP+ABC spends 6 of the 30 evaluations of every generation on "
         r"Artificial-Bee-Colony onlooker moves (one medoid moved to one of its 10 nearest pool neighbours, kept only "
         r"if $f$ improves). $f$ after 25\%, 50\% and 100\% of the budget (median; lower is better); evaluations to "
         r"reach the worse of the two final values of each seed (median); $p$: two-sided Wilcoxon signed-rank test "
         r"paired by seed, Holm-adjusted across the three sets; bold: $p<0.05$.}\label{tab:abc}",
         r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.2pt}",
         r"\begin{tabular}{@{}l" + "r" * 16 + "@{}}", r"\toprule",
         r" & & \multicolumn{3}{c}{$f$ at 25\%} & \multicolumn{3}{c}{$f$ at 50\%} & \multicolumn{3}{c}{final $f$} & "
         r"\multicolumn{3}{c}{evaluations to target} & \multicolumn{2}{c}{ARI} \\",
         r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}\cmidrule(lr){9-11}\cmidrule(lr){12-14}\cmidrule(l){15-16}",
         r"Set & $N$ & EP & +ABC & $p$ & EP & +ABC & $p$ & EP & +ABC & $p$ & EP & +ABC & $p$ & EP & +ABC \\",
         r"\midrule", *rows, r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(TAB / "abc.tex", L)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "figure.dpi": 150})
    fig, axes = plt.subplots(1, len(res), figsize=(7.2, 2.3), squeeze=False)
    for ax, d in zip(axes[0], res):
        ca, cb = res[d]["curves"]
        ref = min(ca.min(), cb.min())
        x = MU * (np.arange(ca.shape[1]) + 1)
        for c, col, lab in ((ca, "#1f4e9c", "DM-EP"), (cb, "#d97706", "DM-EP + ABC")):
            ex = (c - ref) / abs(ref) * 100 + 1e-4
            ax.plot(x, np.median(ex, axis=0), color=col, lw=1.6, label=lab)
            ax.fill_between(x, np.percentile(ex, 25, axis=0), np.percentile(ex, 75, axis=0), color=col, alpha=0.18,
                            lw=0)
        ax.set_yscale("log"); ax.set_xlabel("evaluations"); ax.grid(alpha=0.3, lw=0.5)
        ax.set_title(SETS[d] + f" ($N={res[d]['n']:,}$)".replace(",", "{,}"), fontsize=7.5)
    axes[0][0].set_ylabel("excess over best $f$ (%)")
    axes[0][0].legend(frameon=False, fontsize=6.5)
    fig.tight_layout()
    fig.savefig(FIG / "abc.pdf", bbox_inches="tight"); fig.savefig(FIG / "abc.svg", bbox_inches="tight")
    plt.close(fig)

    summ = {d: {k: v for k, v in r.items() if k != "curves"} for d, r in res.items()}
    summ["p_holm"] = padj
    (ROOT / "results" / "tables" / "abc_summary.json").write_text(json.dumps(summ, indent=1))
    for d in res:
        print(d, {k: v for k, v in summ[d].items()})
    print({k: {d: round(p, 4) for d, p in v.items()} for k, v in padj.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
