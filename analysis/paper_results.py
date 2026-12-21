#!/usr/bin/env python
"""Every table and figure of the paper, from the run records only (results/runs, results/scaling.csv).

    python analysis/paper_results.py            # writes paper/tables/*.tex, paper/figures/*.pdf, results/tables/paper_summary.md

Statistics: two-sided Wilcoxon signed-rank tests paired by seed (seeds 0-29); for a deterministic method the single
value is compared with DM-EP's 30 values by the one-sample signed-rank test. Holm's correction is applied across the
15 datasets within each pairwise comparison, alpha = 0.05. Friedman test on the per-dataset median ARI, average ranks, and the Nemenyi critical difference of the average ranks
(Demsar 2006) for the reference method against each other method.
Labels are used here only to score; nothing is tuned.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import friedmanchisquare, rankdata, spearmanr, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

RUNS = ROOT / "results" / "runs"
TAB = ROOT / "paper" / "tables"
FIG = ROOT / "paper" / "figures"
SUMMARY = ROOT / "results" / "tables" / "paper_summary.md"
SEEDS = list(range(30))
ALPHA = 0.05

PRETTY = {"iris": "Iris", "wine": "Wine", "seeds": "Seeds", "blobs_convex": "Blobs-convex",
          "blobs_mild": "Blobs-mild", "blobs_hard": "Blobs-hard", "circles": "Circles",
          "circles_noisy": "Circles-noisy", "moons": "Moons", "moons_noisy": "Moons-noisy", "spirals": "Spirals",
          "breast_cancer": "WDBC", "banknote": "Banknote", "digits": "Digits", "pendigits": "Pendigits"}
SYNTH = ["blobs_convex", "blobs_mild", "blobs_hard", "circles", "circles_noisy", "moons", "moons_noisy", "spirals"]
NAME = {"dmep": "DM-EP", "dmep_true_k": "DM-EP$_k$", "sdps": "SDPS", "random_search": "RS",
        "kmeanspp_true_k": "K-Means++", "kmeanspp_ksel": "K-Means++$_s$", "woa_true_k": "WOA-kMed",
        "woa_ksel": "WOA-kMed$_s$", "fasterpam_true_k": "FasterPAM", "spectral_true_k": "Spectral",
        "dpc_true_k": "DPC", "dbscan": "DBSCAN", "hdbscan": "HDBSCAN", "cc_diagnostic": "Components",
        "dmep_no_sa": "no self-adaptation", "dmep_blind_move": "blind displacement",
        "dmep_blind_birth": "blind birth", "dmep_no_struct": "no birth/death",
        "dmep_all_points": "all points as candidates", "dmep_no_filter": "no density filter",
        "dmep_p1": "$p=1$ (plain edges)", "dmep_K5": "$K=5$", "dmep_K15": "$K=15$", "dmep_K20": "$K=20$",
        "dynmsc_euclid": "DynMSC", "dynmsc_geo": "DynMSC$_g$",
        "dmep_v1": "single-rate rule (one swap, one $\\tau$)", "dmep_fixed_swap": "one swap on average",
        "dmep_one_factor": "individual $\\tau$ only", "dmep_abc": "ABC hybrid (20\\% bee moves)",
        "dmep_K3": "$K=3$", "dmep_K7": "$K=7$", "dmep_K30": "$K=30$", "dmep_drop5": "filter 5\\%",
        "dmep_drop25": "filter 25\\%", "dmep_drop35": "filter 35\\%"}
FREE = ["dmep", "sdps", "random_search", "dynmsc_geo", "kmeanspp_ksel", "woa_ksel", "dynmsc_euclid", "dbscan",
        "hdbscan"]
TRUEK = ["dmep_true_k", "kmeanspp_true_k", "fasterpam_true_k", "dpc_true_k", "woa_true_k", "spectral_true_k"]
# unified comparison asked for in the review: DM-EP (not told k) against every baseline family at once, including the
# reference methods that ARE told k (FasterPAM, DPC, spectral clustering); 12 methods
UNIFIED = FREE + ["fasterpam_true_k", "dpc_true_k", "spectral_true_k"]
DET = {"dbscan", "hdbscan", "dpc_true_k", "cc_diagnostic"}
SAME_F = ["dmep", "dmep_true_k", "sdps", "random_search", "dmep_no_sa", "dmep_blind_move", "dmep_blind_birth",
          "dmep_no_struct", "dmep_all_points", "dmep_no_filter", "dmep_v1", "dmep_fixed_swap", "dmep_one_factor",
          "dmep_abc"]       # same graph, so f values are comparable
# f* (best-known value) is taken only over searches that share DM-EP's candidate pool, so that the optimality gap
# measures the search and not the pool; the two pool variants can therefore have a negative gap.
SAME_POOL = [m for m in SAME_F if m not in ("dmep_all_points", "dmep_no_filter")]


def write_tex(path, lines):
    """Write a LaTeX table; the tabular is wrapped in \\fitbox (defined in main.tex), which shrinks it to the
    line width only when it is wider."""
    text = "\n".join(lines) + "\n"
    text = text.replace(r"\begin{tabular}", r"\fitbox{\begin{tabular}").replace(r"\end{tabular}", r"\end{tabular}}")
    # the paper is single-column; sn-jnl wraps every `table` in threeparttable, which a resized tabular breaks,
    # while `table*` is left alone and has the same width here
    text = (text.replace(r"\begin{table}[t]", r"\begin{table*}[t]").replace(r"\end{table}", r"\end{table*}")
            .replace(r"\begin{table*}[t]", r"\begin{table*}[!htbp]"))
    Path(path).write_text(text)


def fstar_of(idx, d):
    return min(np.nanmin(x) for x in (vals(idx, d, mm, "f") for mm in SAME_POOL) if x is not None)
ABL = ["dmep_v1", "dmep_fixed_swap", "dmep_one_factor", "dmep_abc", "dmep_no_sa", "dmep_blind_move",
       "dmep_blind_birth", "dmep_no_struct", "dmep_all_points", "dmep_no_filter"]
SENS_K = [(3, "dmep_K3"), (5, "dmep_K5"), (7, "dmep_K7"), (10, "dmep"), (15, "dmep_K15"), (20, "dmep_K20"),
          (30, "dmep_K30")]
SENS_DROP = [(5, "dmep_drop5"), (15, "dmep"), (25, "dmep_drop25"), (35, "dmep_drop35")]
SENS = [m for _, m in SENS_K] + ["dmep_p1", "dmep_drop5", "dmep_drop25", "dmep_drop35"]


# ---------------------------------------------------------------------------------------------------------- data
LEGACY = ROOT / "results" / "runs_legacy"
# DynMSC, added after the main run by experiments/dynmsc_baseline.py (same seeds, same data; its own folder so the
# code hash of the main records stays valid).
EXTRA = ROOT / "results" / "runs_dynmsc"
# DM-EP as revised in phase 3 (Schwefel two-factor step size, sigma-dependent swap count) and all its variants. Its
# own folder because the code version changed; the DM-EP records of results/runs (phase-2 rule) are not used, the
# phase-2 rule is re-run here as the variant dmep_v1 (identical records, same seeds).
V2 = ROOT / "results" / "runs_v2"


def load(runs: Path):
    """Records of this code version; missing (dataset, method, seed) cells are filled from results/runs_legacy
    (the team's earlier run of the identical code, used only for Pendigits WOA-kMedoids_s and K-Means++_s seeds
    7-29, after seeds 0-6 were re-run here and reproduced k, ARI and the label hash exactly)."""
    idx = defaultdict(dict)
    n_of = {}
    for src, legacy in ((Path(runs), False), (V2, False), (EXTRA, False), (LEGACY, True)):
        for p in sorted(src.glob("*/*.json")):
            if src != V2 and p.name.startswith("dmep"):
                continue                                     # phase-2 DM-EP records: superseded by results/runs_v2
            try:
                r = json.loads(p.read_text())
            except (OSError, ValueError):
                continue
            key = (r["dataset"], r["method"])
            if legacy and r["seed"] in idx[key]:
                continue
            r["legacy"] = legacy
            idx[key][r["seed"]] = r
            n_of[r["dataset"]] = r["n"]
    datasets = sorted(n_of, key=lambda d: (n_of[d], d))
    return idx, datasets, n_of


def vals(idx, d, m, key="ari"):
    """Per-seed values (seed order) for a seeded method; the single value repeated for a deterministic one."""
    recs = idx.get((d, m), {})
    if not recs:
        return None
    if m in DET:
        r = recs.get(None)
        if r is None:
            return None
        v = r[key]
        return np.full(len(SEEDS), np.nan if v is None else float(v))
    out = []
    for s in SEEDS:
        r = recs.get(s)
        if r is None:
            return None
        v = r["extra"]["f"] if key == "f" else r.get(key)
        out.append(np.nan if v is None else float(v))
    return np.array(out)


def total_seconds(idx, d, m):
    recs = idx.get((d, m), {})
    out = []
    for r in recs.values():
        if r.get("legacy"):
            continue                                # other machine: never mix its wall times
        pre = r.get("precompute_seconds") or {}
        extra = sum(pre.values()) if m.startswith("dmep") or m in ("sdps", "random_search") else 0.0
        out.append(float(r["seconds"]) + extra)
    return np.array(out) if out else None


def wilcoxon_p(a, b) -> float:
    d = np.asarray(a, float) - np.asarray(b, float)
    d = d[np.isfinite(d)]
    if d.size == 0 or np.allclose(d, 0.0):
        return 1.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)


def holm(ps: dict) -> dict:
    keys = [k for k in ps if ps[k] is not None]
    order = sorted(keys, key=lambda k: ps[k])
    m = len(order)
    adj, running = {}, 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (m - i) * ps[k]))
        adj[k] = running
    return adj


def compare(idx, datasets, ref, other, key="ari", higher_better=True):
    """Per dataset: '+' ref significantly better, '-' worse, '=' no significant difference (Holm across datasets)."""
    ps, diffs = {}, {}
    for d in datasets:
        a, b = vals(idx, d, ref, key), vals(idx, d, other, key)
        if a is None or b is None:
            continue
        ps[d] = wilcoxon_p(a, b)
        diffs[d] = float(np.nanmedian(a) - np.nanmedian(b)) if other not in DET else float(np.nanmedian(a - b))
    adj = holm(ps)
    out = {}
    for d, p in adj.items():
        better = diffs[d] > 0 if higher_better else diffs[d] < 0
        out[d] = ("+" if better else "-") if (p < ALPHA and diffs[d] != 0) else "="
    return out, adj


def med(x):
    return float(np.nanmedian(x)) if x is not None and np.isfinite(x).any() else float("nan")


def fmt(x, nd=3):
    return "--" if x is None or not np.isfinite(x) else f"{x:.{nd}f}"


# ---------------------------------------------------------------------------------------------------- tables
# Nemenyi two-tailed critical values q_0.05 for k = 2..10 compared methods (Demsar 2006, Table 5a)
Q05 = {2: 1.960, 3: 2.343, 4: 2.569, 5: 2.728, 6: 2.850, 7: 2.949, 8: 3.031, 9: 3.102, 10: 3.164,
       # k > 10 is beyond Demsar's table: studentized range q_0.95(k, inf) / sqrt(2) from scipy, which reproduces
       # the tabulated values above to the third decimal
       11: 3.219, 12: 3.268, 13: 3.313}


def nemenyi_cd(k: int, n: int) -> float:
    return Q05[k] * np.sqrt(k * (k + 1) / (6.0 * n))


def quality_table(idx, datasets, methods, ref, key, caption, label, path, diag=None):
    """Median score per dataset; markers vs ref; bold best; W/T/L and Friedman average rank rows."""
    cmp = {m: compare(idx, datasets, ref, m, key)[0] for m in methods if m != ref}
    medians = {d: {m: med(vals(idx, d, m, key)) for m in methods} for d in datasets}
    cols = methods + ([diag] if diag else [])
    lines = [r"\begin{table*}[t]", r"\caption{" + caption + r"}\label{" + label + "}", r"\centering\scriptsize",
             r"\setlength{\tabcolsep}{3.2pt}", r"\begin{tabular}{@{}l" + "c" * len(cols) + "@{}}", r"\toprule",
             "Dataset & " + " & ".join(NAME[m] for m in methods) + (f" & \\textit{{{NAME[diag]}}}" if diag else "")
             + r" \\", r"\midrule"]
    complete = []
    for d in datasets:
        row = medians[d]
        good = [row[m] for m in methods if np.isfinite(row[m])]
        best = max(good) if good else None
        cells = []
        for m in methods:
            s = fmt(row[m])
            if best is not None and np.isfinite(row[m]) and abs(row[m] - best) < 5e-4:
                s = r"\textbf{" + s + "}"
            if m != ref and d in cmp[m]:
                mark = {"+": r"$^{+}$", "-": r"$^{-}$", "=": r"$^{\approx}$"}[cmp[m][d]]
                s += mark
            cells.append(s)
        if diag:
            cells.append(r"\textit{" + fmt(med(vals(idx, d, diag, key))) + "}")
        lines.append(PRETTY[d] + " & " + " & ".join(cells) + r" \\")
        if all(np.isfinite(row[m]) for m in methods):
            complete.append(d)
    lines.append(r"\midrule")
    wtl = []
    for m in methods:
        if m == ref:
            wtl.append("--")
            continue
        c = list(cmp[m].values())
        wtl.append(f"{c.count('+')}/{c.count('=')}/{c.count('-')}")
    lines.append(r"W/T/L of " + NAME[ref] + " & " + " & ".join(wtl) + (" &" if diag else "") + r" \\")
    ranks, fried_p, cd, beyond = None, None, None, []
    if len(complete) >= 3:
        M = np.array([[medians[d][m] for m in methods] for d in complete])
        R = np.array([rankdata(-row) for row in M])
        ranks = R.mean(axis=0)
        try:
            fried_p = float(friedmanchisquare(*M.T).pvalue)
        except ValueError:
            fried_p = 1.0
        cd = float(nemenyi_cd(len(methods), len(complete)))
        r_ref = ranks[methods.index(ref)]
        beyond = [m for m, r in zip(methods, ranks) if m != ref and abs(r - r_ref) > cd]
        lines.append("Average rank & " + " & ".join(f"{r:.2f}" for r in ranks) + (" &" if diag else "") + r" \\")
    lines += [r"\botrule", r"\end{tabular}"]
    foot = (r"\footnotesize Median over 30 seeds (deterministic methods: their single value). Markers on a baseline "
            r"compare it with " + NAME[ref] + r": $^{+}$ " + NAME[ref] + r" significantly better, $^{-}$ significantly "
            r"worse, $^{\approx}$ no significant difference (two-sided Wilcoxon signed-rank, paired by seed, Holm "
            r"across datasets, $\alpha=0.05$). W/T/L counts these per column. Best median per row in bold.")
    if fried_p is not None:
        foot += f" Friedman test over the {len(complete)} datasets: $p={tex_g(fried_p)}$."
        if fried_p < ALPHA:
            foot += (f" Nemenyi critical difference of the average ranks: {cd:.2f}; " + NAME[ref] + " differs by more "
                     "than this only from " + (", ".join(NAME[m] for m in beyond) if beyond else "no method") + ".")
    lines += [r"\par\smallskip\noindent\parbox{\linewidth}{" + foot + "}", r"\end{table*}"]
    write_tex(path, lines)
    return {"cmp": cmp, "medians": medians, "ranks": None if ranks is None else dict(zip(methods, ranks.tolist())),
            "friedman_p": fried_p, "nemenyi_cd": cd, "beyond_cd_of_ref": beyond, "complete": complete}


def kfound_table(idx, datasets, path):
    ms = ["dmep", "sdps", "dynmsc_geo", "kmeanspp_ksel", "woa_ksel", "dynmsc_euclid", "hdbscan", "dbscan"]
    lines = [r"\begin{table}[t]", r"\caption{Number of clusters found without being told $k$: median "
             r"[min, max] over 30 seeds (one value for the deterministic methods).}\label{tab:kfound}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.5pt}",
             r"\begin{tabular}{@{}lrc" + "c" * len(ms) + "@{}}", r"\toprule",
             r"Dataset & $N$ & $k^\ast$ & " + " & ".join(NAME[m] for m in ms) + r" \\", r"\midrule"]
    exact = defaultdict(int)
    for d in datasets:
        any_rec = next(iter(idx[(d, "dmep")].values()))
        kt = any_rec["k_true"]
        cells = []
        for m in ms:
            v = vals(idx, d, m, "k")
            if v is None:
                cells.append("--")
                continue
            if m in DET:
                cells.append(f"{int(v[0])}")
                exact[m] += int(v[0] == kt)
            else:
                cells.append(f"{np.median(v):g} [{int(v.min())}, {int(v.max())}]")
                exact[m] += int(np.median(v) == kt)
        lines.append(f"{PRETTY[d]} & {any_rec['n']} & {kt} & " + " & ".join(cells) + r" \\")
    lines += [r"\midrule", "median $k$ = $k^\\ast$ & & & " + " & ".join(f"{exact[m]}/{len(datasets)}" for m in ms)
              + r" \\", r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)
    return dict(exact)


def optimiser_table(idx, datasets, path):
    """DM-EP vs SDPS vs RS on the shared objective: mean +- std, best, gap to the best-known f*, Holm p-values."""
    rows, summary = [], {}
    c_s, p_s = compare(idx, datasets, "dmep", "sdps", "f", higher_better=False)
    c_r, p_r = compare(idx, datasets, "dmep", "random_search", "f", higher_better=False)
    mk = {"+": r"$^{+}$", "-": r"$^{-}$", "=": r"$^{\approx}$", None: ""}
    for d in datasets:
        fstar = fstar_of(idx, d)
        st = {}
        for m in ("dmep", "sdps", "random_search"):
            v = vals(idx, d, m, "f")
            st[m] = (float(np.mean(v)), float(np.std(v, ddof=1)), float(np.min(v)),
                     (np.mean(v) - fstar) / abs(fstar) * 100.0)
        summary[d] = {"fstar": fstar, **{f"{m}": st[m] for m in st}, "vs_sdps": c_s.get(d), "vs_rs": c_r.get(d),
                      "p_sdps": p_s.get(d), "p_rs": p_r.get(d)}
        e = st["dmep"]
        g2 = lambda x: f"{(0.0 if abs(x) < 0.005 else x):.2f}"
        rows.append(f"{PRETTY[d]} & {fstar:.4f} & {e[0]:.4f} $\\pm$ {e[1]:.4f} & {e[2]:.4f} & {g2(e[3])} & "
                    f"{g2(st['sdps'][3])}{mk[c_s.get(d)]} & {g2(st['random_search'][3])}{mk[c_r.get(d)]} & "
                    f"{p_s.get(d, 1):.1e} & {p_r.get(d, 1):.1e} \\\\")
    w_s, w_r = list(c_s.values()), list(c_r.values())
    lines = [r"\begin{table*}[t]", r"\caption{Search quality on the shared objective $f$ (same graph, pool, fitness and "
             r"3{,}030 evaluations), 30 runs. $f^\ast$: best value found by any run of any search on this objective "
             r"and candidate pool, DM-EP$_k$ and the ablations included (no exact solver exists, so it is a "
             r"best-known value). Gap $=(\bar f-f^\ast)/|f^\ast|$ in \%. Markers "
             r"compare DM-EP with SDPS and RS on $f$: $^{+}$ DM-EP significantly lower (better), $^{-}$ higher, "
             r"$^{\approx}$ no significant difference; $p$: two-sided Wilcoxon signed-rank paired by seed, "
             r"Holm-adjusted across datasets.}\label{tab:optim}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule",
             r" & & \multicolumn{3}{c}{DM-EP} & \multicolumn{2}{c}{Gap (\%)} & \multicolumn{2}{c}{$p$ (DM-EP vs)} \\",
             r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}\cmidrule(l){8-9}",
             r"Dataset & $f^\ast$ & mean $\pm$ std & best & gap (\%) & SDPS & RS & SDPS & RS \\", r"\midrule", *rows,
             r"\midrule",
             f"W/T/L of DM-EP & & & & & {w_s.count('+')}/{w_s.count('=')}/{w_s.count('-')} & "
             f"{w_r.count('+')}/{w_r.count('=')}/{w_r.count('-')} & & \\\\",
             r"\botrule", r"\end{tabular}", r"\end{table*}"]
    write_tex(path, lines)
    return summary


def tex_g(x) -> str:
    """Two significant digits in TeX math: 0.014, or 6.8\\times10^{-9} instead of 6.8e-09."""
    t = f"{x:.2g}"
    if "e" not in t:
        return t
    a, b = t.split("e")
    return a + r"\times10^{" + str(int(b)) + "}"


def fmt_p(p) -> str:
    """p-value for a table cell; bold when below alpha."""
    if p is None or not np.isfinite(p):
        return "--"
    s = "$<$0.001" if p < 0.001 else f"{p:.3f}"
    return r"\textbf{" + s + "}" if p < ALPHA else s


def ablation_table(idx, datasets, path):
    """One row per variant. Per dataset: Wilcoxon paired by seed (W/T/L). Per row: Wilcoxon signed-rank test over the
    datasets (paired per dataset: the variant's optimality gap or median ARI against full DM-EP's), Holm-adjusted
    across the variants (Demsar 2006)."""
    stats, summary = {}, {}
    gap_of = {}
    for d in datasets:
        fstar = fstar_of(idx, d)
        gap_of[d] = (np.mean(vals(idx, d, "dmep", "f")) - fstar) / abs(fstar) * 100.0
    for m in ABL:
        ds = [d for d in datasets if vals(idx, d, m) is not None]
        c_f, _ = compare(idx, ds, "dmep", m, "f", higher_better=False)
        c_a, _ = compare(idx, ds, "dmep", m, "ari")
        gap = np.array([(np.mean(vals(idx, d, m, "f")) - fstar_of(idx, d)) / abs(fstar_of(idx, d)) * 100.0
                        for d in ds])
        gap_ref = np.array([gap_of[d] for d in ds])
        ari = np.array([med(vals(idx, d, m)) for d in ds])
        b = np.array([med(vals(idx, d, "dmep")) for d in ds])
        stats[m] = dict(ds=ds, cf=list(c_f.values()), ca=list(c_a.values()), gap=gap, ari=ari, b=b,
                        pf=wilcoxon_p(gap, gap_ref), pa=wilcoxon_p(ari, b))
    pf = holm({m: stats[m]["pf"] for m in ABL})
    pa = holm({m: stats[m]["pa"] for m in ABL})
    rows = []
    for m in ABL:
        st = stats[m]
        cf, ca, gap, ari, b = st["cf"], st["ca"], st["gap"], st["ari"], st["b"]
        summary[m] = {"n": len(st["ds"]), "f_wtl": (cf.count("+"), cf.count("="), cf.count("-")),
                      "ari_wtl": (ca.count("+"), ca.count("="), ca.count("-")), "mean_gap": float(np.mean(gap)),
                      "mean_ari": float(np.mean(ari)), "mean_ari_dmep": float(np.mean(b)),
                      "p_f_holm": pf[m], "p_ari_holm": pa[m],
                      "per_dataset_ari": {d: float(a) for d, a in zip(st["ds"], ari)}}
        rows.append(f"{NAME[m]} & {len(st['ds'])} & {np.mean(gap):.2f} & {cf.count('+')}/{cf.count('=')}/{cf.count('-')}"
                    f" & {fmt_p(pf[m])} & {np.mean(ari):.3f} ({np.mean(b):.3f}) & "
                    f"{ca.count('+')}/{ca.count('=')}/{ca.count('-')} & {fmt_p(pa[m])} \\\\")
    gap_d = [gap_of[d] for d in datasets]
    lines = [r"\begin{table}[t]", r"\caption{Ablation of DM-EP. Gap: mean optimality gap on $f$ (\%) over the "
             r"datasets, relative to the best value found on DM-EP's candidate pool (DM-EP itself: "
             + f"{np.mean(gap_d):.2f}" + r"\%); the two pool variants search a larger candidate set, so their gap can "
             r"be negative. The first four rows concern the mutation schedule (Section~\ref{sec:schwefel}) and the "
             r"optional ABC hybrid. W/T/L: datasets where full DM-EP is significantly better / not different / worse than the "
             r"variant (Wilcoxon signed-rank paired by seed, Holm across datasets). $p$: two-sided Wilcoxon "
             r"signed-rank test over the datasets, paired per dataset (the variant's gap, or median ARI, against full "
             r"DM-EP's), Holm-adjusted across the " + str(len(ABL)) + r" variants; bold: $p<0.05$. ARI: mean over datasets "
             r"of the median ARI, with full DM-EP on the same datasets in brackets.}\label{tab:ablation}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lrrcrrcr@{}}", r"\toprule",
             r"Variant & sets & gap & W/T/L on $f$ & $p$ ($f$) & ARI (DM-EP) & W/T/L on ARI & $p$ (ARI) \\",
             r"\midrule", *rows, r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)
    summary["dmep_gap"] = float(np.mean(gap_d))
    return summary


def ablation_p_table(idx, datasets, key, path):
    """Appendix: the Holm-adjusted per-dataset Wilcoxon p-value (paired by seed) of full DM-EP against every ablation
    variant, on f or on ARI, with the direction of a significant difference."""
    hb = key != "f"
    cols = []
    for m in ABL:
        mk, adj = compare(idx, datasets, "dmep", m, key, higher_better=hb)
        cols.append((m, mk, adj))
    short = {m: f"A{i}" for i, m in enumerate(ABL, 1)}
    legend = "; ".join(f"{short[m]}: {NAME[m]}" for m in ABL)
    what = "objective $f$" if key == "f" else "ARI"
    lines = [r"\begin{table}[t]", r"\caption{Ablation, dataset by dataset: Holm-adjusted $p$-value of the two-sided "
             r"Wilcoxon signed-rank test (paired by seed, 30 seeds) of full DM-EP against each variant on the " + what +
             r"; $^{+}$ DM-EP significantly better, $^{-}$ significantly worse, bold: $p<0.05$; -- not run "
             r"(all points as candidates: $N\le2{,}000$ only). Variants: " + legend + r".}\label{tab:ablation_p_"
             + key + "}", r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.4pt}",
             r"\begin{tabular}{@{}l" + "r" * len(ABL) + "@{}}", r"\toprule",
             "Dataset & " + " & ".join(short[m] for m in ABL) + r" \\", r"\midrule"]
    for d in datasets:
        cells = []
        for m, mk, adj in cols:
            if d not in adj:
                cells.append("--")
                continue
            c = fmt_p(adj[d])
            if mk[d] != "=":
                c += {"+": r"$^{+}$", "-": r"$^{-}$"}[mk[d]]
            cells.append(c)
        lines.append(PRETTY[d] + " & " + " & ".join(cells) + r" \\")
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)


def sensitivity_table(idx, datasets, path):
    """Median ARI per dataset for every setting of the graph and pool parameters; markers vs the default; W/T/L and a
    Wilcoxon test over the datasets per setting, Holm-adjusted across the settings."""
    cmp = {m: compare(idx, datasets, "dmep", m, "ari")[0] for m in SENS if m != "dmep"}
    head = ([f"$K={K}$" for K, _ in SENS_K] + ["$p=1$"] +
            [f"{q}\\%" for q, m in SENS_DROP if m != "dmep"])
    lines = [r"\begin{table}[t]", r"\caption{Sensitivity of DM-EP to its graph and pool parameters: neighbourhood size "
             r"$K$, which is also the bandwidth of the density estimate (default 10), Fermat exponent $p$ (default 2; "
             r"$p=1$ gives plain edge lengths) and the share of low-density points removed from the candidate pool "
             r"(default 15\%). Median ARI over 30 seeds; markers compare the default with each setting as in "
             r"Table~\ref{tab:ari_free}.}\label{tab:sens}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.4pt}",
             r"\begin{tabular}{@{}l" + "c" * len(SENS_K) + "c" + "c" * 3 + "@{}}", r"\toprule",
             r" & \multicolumn{" + str(len(SENS_K)) + r"}{c}{neighbourhood size / bandwidth} & & "
             r"\multicolumn{3}{c}{density filter} \\",
             r"\cmidrule(lr){2-" + str(1 + len(SENS_K)) + r"}\cmidrule(l){" + str(3 + len(SENS_K)) + "-"
             + str(5 + len(SENS_K)) + "}",
             "Dataset & " + " & ".join(head) + r" \\", r"\midrule"]
    summ = {}
    for d in datasets:
        cells = []
        for m in SENS:
            v = med(vals(idx, d, m))
            sv = fmt(v)
            if m != "dmep" and d in cmp[m]:
                sv += {"+": r"$^{+}$", "-": r"$^{-}$", "=": r"$^{\approx}$"}[cmp[m][d]]
            cells.append(sv)
            summ.setdefault(m, {})[d] = v
        lines.append(PRETTY[d] + " & " + " & ".join(cells) + r" \\")
    wt = []
    for m in SENS:
        if m == "dmep":
            wt.append("--")
            continue
        c = list(cmp[m].values())
        wt.append(f"{c.count('+')}/{c.count('=')}/{c.count('-')}")
    base = np.array([summ["dmep"][d] for d in datasets])
    praw = {m: wilcoxon_p(np.array([summ[m][d] for d in datasets]), base) for m in SENS if m != "dmep"}
    padj = holm(praw)
    meds = [fmt(float(np.median([summ[m][d] for d in datasets]))) for m in SENS]
    lines += [r"\midrule", "median over datasets & " + " & ".join(meds) + r" \\",
              "W/T/L of the default & " + " & ".join(wt) + r" \\",
              "$p$ over datasets & " + " & ".join("--" if m == "dmep" else fmt_p(padj[m]) for m in SENS) + r" \\",
              r"\botrule", r"\end{tabular}",
              r"\par\smallskip\noindent\parbox{\linewidth}{\footnotesize $p$: two-sided Wilcoxon signed-rank test "
              r"over the datasets on the median ARI, paired per dataset against the default, Holm-adjusted across the "
              + str(len(praw)) + r" settings; bold: $p<0.05$.}", r"\end{table}"]
    write_tex(path, lines)
    summ["p_over_datasets_holm"] = padj
    summ["median_over_datasets"] = {m: float(np.median([summ[m][d] for d in datasets])) for m in SENS}
    return summ, {m: list(c.values()) for m, c in cmp.items()}


def misspec_analysis(idx, datasets):
    """Does the objective prefer the wrong k? Compare DM-EP (k free) with DM-EP (true k) on f and ARI."""
    out = {}
    for d in datasets:
        f_free, f_true = vals(idx, d, "dmep", "f"), vals(idx, d, "dmep_true_k", "f")
        a_free, a_true = vals(idx, d, "dmep"), vals(idx, d, "dmep_true_k")
        if any(x is None for x in (f_free, f_true, a_free, a_true)):
            continue
        fa, aa = [], []
        for m in SAME_F:
            fv, av = vals(idx, d, m, "f"), vals(idx, d, m)
            if fv is not None:
                fa += fv.tolist()
                aa += av.tolist()
        rho = spearmanr(fa, aa).statistic if np.std(aa) > 0 else float("nan")
        out[d] = {"f_free": med(f_free), "f_true": med(f_true), "ari_free": med(a_free), "ari_true": med(a_true),
                  "objective_prefers_free": bool(med(f_free) < med(f_true)),
                  "spearman_f_ari": float(rho) if np.isfinite(rho) else float("nan")}
    return out


def misspec_table(ms: dict, datasets, path):
    lines = [r"\begin{table}[t]", r"\caption{Is the objective or the search the limit? Median $f$ and ARI of DM-EP "
             r"with $k$ searched and with $k$ fixed to the true value. When $f_{\text{free}}<f_{k^\ast}$ the objective "
             r"itself ranks a partition with the wrong $k$ above the one with the true $k$. $\rho$: Spearman "
             r"correlation between $f$ and ARI over all runs on the shared objective (negative is desirable, since "
             r"$f$ is minimised).}\label{tab:misspec}", r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}",
             r"\begin{tabular}{@{}lrrrrr@{}}", r"\toprule",
             r"Dataset & $f_{\text{free}}$ & $f_{k^\ast}$ & ARI$_{\text{free}}$ & ARI$_{k^\ast}$ & $\rho(f,\text{ARI})$ \\",
             r"\midrule"]
    for d in datasets:
        if d not in ms:
            continue
        r = ms[d]
        star = r"$^\dagger$" if r["objective_prefers_free"] and r["ari_true"] > r["ari_free"] + 0.01 else ""
        lines.append(f"{PRETTY[d]}{star} & {r['f_free']:.4f} & {r['f_true']:.4f} & {r['ari_free']:.3f} & "
                     f"{r['ari_true']:.3f} & {fmt(r['spearman_f_ari'], 2)} \\\\")
    lines += [r"\botrule", r"\end{tabular}", r"\par\smallskip\noindent\parbox{\linewidth}{\footnotesize $^\dagger$ the "
              r"objective prefers the free-$k$ solution although the true-$k$ solution has a higher ARI.}",
              r"\end{table}"]
    write_tex(path, lines)


def runtime_table(idx, datasets, path):
    ms = ["dmep", "sdps", "dynmsc_geo", "kmeanspp_ksel", "woa_ksel", "dynmsc_euclid", "kmeanspp_true_k",
          "fasterpam_true_k", "dpc_true_k", "spectral_true_k", "hdbscan"]
    lines = [r"\begin{table}[t]", r"\caption{Median wall time per run in seconds (graph, pool and table included "
             r"for DM-EP and SDPS, the $N\times N$ matrix for FasterPAM and DynMSC), measured under the parallel batch run (7 "
             r"workers, one BLAS thread each; DynMSC: 4 workers, run afterwards).}"
             r"\label{tab:time}", r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.4pt}",
             r"\begin{tabular}{@{}l" + "r" * len(ms) + "@{}}", r"\toprule",
             "Dataset & " + " & ".join(NAME[m] for m in ms) + r" \\", r"\midrule"]
    for d in datasets:
        cells = []
        for m in ms:
            t = total_seconds(idx, d, m)
            cells.append("--" if t is None else (f"{np.median(t):.2f}" if np.median(t) < 100 else f"{np.median(t):.0f}"))
        lines.append(PRETTY[d] + " & " + " & ".join(cells) + r" \\")
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)


def scaling_table(path_csv: Path, path_tex: Path):
    if not path_csv.exists():
        return None
    rows = list(csv.DictReader(path_csv.open()))
    by = defaultdict(list)
    for r in rows:
        by[(r["method"], int(r["n"]))].append((float(r["seconds"]), float(r["extra_rss_mb"]), float(r["ari"])))
    methods = [m for m in ["dmep", "sdps", "kmeanspp_true_k", "woa_true_k", "fasterpam_true_k", "dpc_true_k",
                           "spectral_true_k", "hdbscan"] if any(k[0] == m for k in by)]
    sizes = sorted({k[1] for k in by})
    slope = {}
    for m in methods:
        pts = [(n, np.median([x[0] for x in by[(m, n)]])) for n in sizes if (m, n) in by]
        if len(pts) >= 3:
            x, y = np.log([p[0] for p in pts]), np.log([p[1] for p in pts])
            slope[m] = float(np.polyfit(x, y, 1)[0])
    lines = [r"\begin{table}[t]", r"\caption{Scalability on nested Covertype subsamples: median wall time (s) and, "
             r"in brackets, the extra peak memory of the run (MB); one run at a time, each in a fresh process. "
             r"Slope: least-squares exponent $b$ of time $\propto N^{b}$. -- : not run (quadratic memory).}"
             r"\label{tab:scaling}", r"\centering\scriptsize", r"\setlength{\tabcolsep}{2.5pt}",
             r"\begin{tabular}{@{}l" + "r" * len(sizes) + "r@{}}", r"\toprule",
             "Method & " + " & ".join(f"$N={n // 1000}$k" for n in sizes) + r" & slope \\", r"\midrule"]
    for m in methods:
        cells = []
        for n in sizes:
            if (m, n) in by:
                t = np.median([x[0] for x in by[(m, n)]])
                mem = np.median([x[1] for x in by[(m, n)]])
                cells.append(f"{t:.1f} ({mem:.0f})")
            else:
                cells.append("--")
        lines.append(NAME[m] + " & " + " & ".join(cells) + f" & {fmt(slope.get(m), 2)} \\\\")
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path_tex, lines)
    return {"slope": slope, "by": {f"{k[0]}@{k[1]}": v for k, v in by.items()}}


def speed_analysis(idx, datasets):
    """Paired by seed: does DM-EP start where RS starts (same first 30 sets), and how many evaluations do DM-EP and
    SDPS need to reach the final best value of random search with the same seed?"""
    out = {}
    for d in datasets:
        same_start, need = 0, {"dmep": [], "sdps": []}
        reached = {"dmep": 0, "sdps": 0}
        for s_ in SEEDS:
            rs = idx.get((d, "random_search"), {}).get(s_)
            if rs is None:
                continue
            target = rs["best_so_far"][-1]
            for m in ("dmep", "sdps"):
                r = idx.get((d, m), {}).get(s_)
                if r is None:
                    continue
                b = np.asarray(r["best_so_far"])
                hit = np.flatnonzero(b <= target + 1e-12)
                if hit.size:
                    reached[m] += 1
                    need[m].append(int((hit[0] + 1) * 30))
            e = idx.get((d, "dmep"), {}).get(s_)
            if e is not None and abs(e["best_so_far"][0] - rs["best_so_far"][0]) < 1e-12:
                same_start += 1
        out[d] = {"same_start": same_start,
                  **{f"reach_{m}": reached[m] for m in need},
                  **{f"evals_{m}": (float(np.median(v)) if v else None) for m, v in need.items()}}
    return out


# ------------------------------------------------------------------------------------- statistical summary
def group_tests(res: dict, methods: list, ref: str) -> dict:
    """Per baseline: W/T/L (per-dataset Wilcoxon, paired by seed), Friedman average rank, and the Wilcoxon signed-rank
    test over the datasets on the per-dataset medians, Holm-adjusted across the baselines of the group."""
    ds = res["complete"]
    a = np.array([res["medians"][d][ref] for d in ds])
    raw, sign = {}, {}
    for m in methods:
        if m == ref:
            continue
        b = np.array([res["medians"][d][m] for d in ds])
        raw[m] = wilcoxon_p(a, b)
        sign[m] = float(np.median(a - b))
    adj = holm(raw)
    out = {}
    for m in methods:
        if m == ref:
            continue
        c = list(res["cmp"][m].values())
        out[m] = {"wtl": (c.count("+"), c.count("="), c.count("-")), "rank": res["ranks"][m], "p": adj[m],
                  "ref_better": sign[m] > 0}
    return out


def stats_summary_table(res: dict, path):
    """One table: every baseline against DM-EP (or DM-EP_k) on ARI and NMI over all datasets."""
    groups = [("All baselines in one comparison (unified); reference DM-EP", "dmep", UNIFIED, "ari_unified",
               "nmi_unified"),
              ("Not told $k$; reference DM-EP", "dmep", FREE, "ari_free", "nmi_free"),
              ("Told the true $k$; reference DM-EP$_k$", "dmep_true_k", TRUEK, "ari_truek", "nmi_truek")]
    lines = [r"\begin{table}[t]", r"\caption{Statistical summary over all datasets, for ARI and NMI. W/T/L: datasets on "
             r"which the reference is significantly better / not different / worse than the baseline (two-sided "
             r"Wilcoxon signed-rank test paired by seed, Holm across datasets, $\alpha=0.05$). Rank: Friedman average "
             r"rank within the group (1 is best). $p$: two-sided Wilcoxon signed-rank test over the datasets on the "
             r"per-dataset medians, Holm-adjusted across the baselines of the group; bold when $p<0.05$, with "
             r"$^{+}$ if the reference is better and $^{-}$ if it is worse. The Nemenyi critical differences (CD) are "
             r"drawn in Figure~\ref{fig:cd}.}\label{tab:stats}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3.5pt}", r"\begin{tabular}{@{}lcrrcrr@{}}", r"\toprule",
             r" & \multicolumn{3}{c}{ARI} & \multicolumn{3}{c}{NMI} \\", r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
             r"Method & W/T/L & rank & $p$ & W/T/L & rank & $p$ \\"]
    summary = {}
    for title, ref, methods, ka, kn in groups:
        A, Nm = res[ka], res[kn]
        ta, tn = group_tests(A, methods, ref), group_tests(Nm, methods, ref)
        gk = ka.replace("ari_", "")
        summary[gk] = {"ari": ta, "nmi": tn, "rank_ref": (A["ranks"][ref], Nm["ranks"][ref]),
                       "friedman": (A["friedman_p"], Nm["friedman_p"]), "cd": (A["nemenyi_cd"], Nm["nemenyi_cd"])}
        lines += [r"\midrule", r"\multicolumn{7}{@{}l}{\textit{" + title + "}}" + r" \\",
                  f"{NAME[ref]} & -- & {A['ranks'][ref]:.2f} & -- & -- & {Nm['ranks'][ref]:.2f} & -- \\\\"]
        def cell(t):
            p = fmt_p(t["p"])
            if t["p"] < ALPHA:
                p += r"$^{+}$" if t["ref_better"] else r"$^{-}$"
            return f"{t['wtl'][0]}/{t['wtl'][1]}/{t['wtl'][2]} & {t['rank']:.2f} & {p}"
        for m in methods:
            if m != ref:
                lines.append(f"{NAME[m]} & {cell(ta[m])} & {cell(tn[m])} \\\\")
        tot = lambda T: tuple(sum(T[m]["wtl"][i] for m in T) for i in range(3))
        wa, wn = tot(ta), tot(tn)
        lines.append(r"\textit{total W/T/L} & " + f"{wa[0]}/{wa[1]}/{wa[2]} & & & {wn[0]}/{wn[1]}/{wn[2]} & & \\\\")
        lines.append(r"\textit{Friedman $p$; CD} & \multicolumn{3}{c}{" + f"$p={tex_g(A['friedman_p'])}$; CD $={A['nemenyi_cd']:.2f}$"
                     + r"} & \multicolumn{3}{c}{" + f"$p={tex_g(Nm['friedman_p'])}$; CD $={Nm['nemenyi_cd']:.2f}$" + r"} \\")
        summary[gk]["total_wtl"] = (wa, wn)
    lines += [r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)
    return summary


def cd_diagram(ax, ranks: dict, cd: float, title: str, ref: str):
    """Critical-difference diagram (Demsar 2006): average ranks on an axis (1 = best, left); methods whose ranks
    differ by at most the Nemenyi CD are joined by a thick bar (not significantly different)."""
    items = sorted(ranks.items(), key=lambda t: t[1])
    k = len(items)
    ax.set_axis_off()
    ax.plot([1, k], [0, 0], color="k", lw=0.8)
    for t in range(1, k + 1):
        ax.plot([t, t], [0, 0.10], color="k", lw=0.8)
        ax.text(t, 0.16, str(t), ha="center", va="bottom", fontsize=6.5)
    ax.plot([1, 1 + cd], [0.62, 0.62], color="k", lw=1.0)
    for x in (1, 1 + cd):
        ax.plot([x, x], [0.56, 0.68], color="k", lw=1.0)
    ax.text(1 + cd / 2, 0.72, f"CD = {cd:.2f}", ha="center", va="bottom", fontsize=6.5)
    cliques = []
    for i in range(k):
        j = i
        while j + 1 < k and items[j + 1][1] - items[i][1] <= cd:
            j += 1
        if j > i:
            cliques.append((i, j))
    cliques = [c for c in cliques if not any(o != c and o[0] <= c[0] and c[1] <= o[1] for o in cliques)]
    for ci, (i, j) in enumerate(cliques):
        y = -0.16 - 0.13 * ci
        ax.plot([items[i][1] - 0.04, items[j][1] + 0.04], [y, y], color="k", lw=2.4, solid_capstyle="round")
    y0, step = -0.30 - 0.13 * len(cliques), 0.30
    half = (k + 1) // 2
    for n, (m, r) in enumerate(items[:half]):
        y = y0 - step * n
        ax.plot([r, r, 0.75], [0, y, y], color="k", lw=0.6)
        ax.text(0.68, y, f"{NAME[m]}  ({r:.2f})", ha="right", va="center", fontsize=6.8,
                color="#1f4e9c" if m == ref else "k", fontweight="bold" if m == ref else "normal")
    for n, (m, r) in enumerate(reversed(items[half:])):
        y = y0 - step * n
        ax.plot([r, r, k + 0.25], [0, y, y], color="k", lw=0.6)
        ax.text(k + 0.32, y, f"({r:.2f})  {NAME[m]}", ha="left", va="center", fontsize=6.8,
                color="#1f4e9c" if m == ref else "k", fontweight="bold" if m == ref else "normal")
    ax.set_xlim(1 - 3.2, k + 3.2)
    ax.set_ylim(y0 - step * max(half, k - half) + 0.05, 1.0)
    ax.set_title(title, fontsize=7.5, pad=2)


def stats_figures(res: dict):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "figure.dpi": 150})
    panels = [("ari_free", "dmep", "ARI, methods not told $k$"), ("nmi_free", "dmep", "NMI, methods not told $k$"),
              ("ari_truek", "dmep_true_k", "ARI, methods told the true $k$"),
              ("nmi_truek", "dmep_true_k", "NMI, methods told the true $k$")]
    fig, axes = plt.subplots(4, 1, figsize=(7.0, 7.4), gridspec_kw={"height_ratios": [1.15, 1.15, 0.85, 0.85]})
    for ax, (key, ref, t) in zip(axes, panels):
        r = res[key]
        note = "" if r["friedman_p"] < ALPHA else " (Friedman not significant: the CD is shown for reference only)"
        cd_diagram(ax, r["ranks"], r["nemenyi_cd"], f"{t}: Friedman $p$ = ${tex_g(r['friedman_p'])}${note}", ref)
    fig.tight_layout(h_pad=0.6)
    fig.savefig(FIG / "cd.pdf"); fig.savefig(FIG / "cd.svg"); plt.close(fig)
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 4.3))
    for ax, (key, t) in zip(axes, [("ari_unified", "ARI"), ("nmi_unified", "NMI")]):
        r = res[key]
        note = "" if r["friedman_p"] < ALPHA else " (Friedman not significant: the CD is shown for reference only)"
        cd_diagram(ax, r["ranks"], r["nemenyi_cd"], f"{t}, all 12 methods: Friedman $p$ = ${tex_g(r['friedman_p'])}${note}",
                   "dmep")
    fig.tight_layout(h_pad=0.6)
    fig.savefig(FIG / "cd_unified.pdf"); fig.savefig(FIG / "cd_unified.svg"); plt.close(fig)


def sensitivity_figure(idx, datasets):
    """ARI against the neighbourhood size K (also the bandwidth of the density estimate, Eq. 3), the effect of the
    Fermat exponent p, and ARI against the density-filter share, per dataset."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "figure.dpi": 150})
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(7.4, 2.75), gridspec_kw={"width_ratios": [1.25, 1, 0.9]})

    def curves(ax, grid, xlabel, default, title):
        xs = [x for x, _ in grid]
        M = []
        for d in datasets:
            y = [med(vals(idx, d, m)) for _, m in grid]
            M.append(y)
            ax.plot(xs, y, color="#1f4e9c" if d in SYNTH else "#d97706", lw=0.8, alpha=0.5, marker="o", ms=2)
        ax.plot(xs, np.median(np.array(M), axis=0), color="k", lw=2.2, marker="o", ms=4,
                label="median over the 15 datasets")
        ax.axvline(default, color="k", ls=":", lw=0.8)
        ax.text(default, 1.07, "default", fontsize=6.3, ha="center")
        ax.set_xticks(xs); ax.set_xlabel(xlabel); ax.set_ylim(-0.05, 1.05); ax.grid(alpha=0.3, lw=0.5)
        ax.set_title(title, fontsize=7.5, pad=10)

    curves(a1, SENS_K, "neighbourhood / density bandwidth $K$", 10, "(a) neighbourhood size $K$ ($p=2$)")
    a1.set_ylabel("median ARI (30 seeds)")
    a1.plot([], [], color="#1f4e9c", lw=0.8, label="synthetic sets")
    a1.plot([], [], color="#d97706", lw=0.8, label="UCI sets")
    a1.legend(frameon=False, fontsize=6.3, loc="upper center", bbox_to_anchor=(1.55, -0.22), ncol=3)
    order = sorted(datasets, key=lambda d: med(vals(idx, d, "dmep")))
    y = np.arange(len(order))
    p2 = [med(vals(idx, d, "dmep")) for d in order]
    p1 = [med(vals(idx, d, "dmep_p1")) for d in order]
    for yi, u, v in zip(y, p1, p2):
        a2.plot([u, v], [yi, yi], color="#9ca3af", lw=1.0)
    a2.scatter(p1, y, s=12, color="#d97706", label="$p=1$", zorder=3)
    a2.scatter(p2, y, s=12, color="#1f4e9c", label="$p=2$ (default)", zorder=3)
    a2.set_yticks(y); a2.set_yticklabels([PRETTY[d] for d in order], fontsize=5.8)
    a2.set_xlabel("median ARI, $K=10$"); a2.set_xlim(-0.05, 1.05); a2.grid(alpha=0.3, lw=0.5, axis="x")
    a2.legend(frameon=False, fontsize=6, loc="lower right"); a2.set_title("(b) Fermat exponent $p$", fontsize=7.5,
                                                                            pad=10)
    curves(a3, SENS_DROP, "low-density points removed (%)", 15, "(c) density filter")
    fig.tight_layout()
    fig.savefig(FIG / "sens.pdf", bbox_inches="tight"); fig.savefig(FIG / "sens.svg", bbox_inches="tight"); plt.close(fig)


# --------------------------------------------------------------------------------------------------- figures
def figures(idx, datasets, scaling_csv: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from dmep import data
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "figure.dpi": 150})
    col = {"dmep": "#1f4e9c", "sdps": "#d97706", "random_search": "#7c7c7c"}

    # convergence
    sets = [d for d in ["moons_noisy", "circles_noisy", "spirals", "breast_cancer", "digits", "pendigits"]
            if d in datasets]
    fig, axes = plt.subplots(2, 3, figsize=(7.0, 3.9))
    for ax, d in zip(axes.ravel(), sets):
        for m in ("dmep", "sdps", "random_search"):
            B = np.array([idx[(d, m)][s]["best_so_far"] for s in SEEDS if s in idx[(d, m)]])
            if B.size == 0:
                continue
            x = np.arange(B.shape[1]) * 30 + 30
            ax.plot(x, np.median(B, axis=0), color=col[m], lw=1.3, label=NAME[m])
            ax.fill_between(x, np.percentile(B, 25, axis=0), np.percentile(B, 75, axis=0), color=col[m], alpha=0.15,
                            lw=0)
        ax.set_title(PRETTY[d])
        ax.set_xlabel("evaluations")
        ax.grid(alpha=0.3, lw=0.5)
    axes[0, 0].set_ylabel("best $f$ (median, IQR)")
    axes[1, 0].set_ylabel("best $f$ (median, IQR)")
    axes[0, 0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "convergence.pdf"); fig.savefig(FIG / "convergence.svg")
    plt.close(fig)

    # partitions on 2-D sets
    sets = [d for d in ["moons_noisy", "circles_noisy", "spirals", "blobs_hard"] if d in datasets]
    ms = ["dmep", "kmeanspp_true_k", "spectral_true_k", "hdbscan"]
    fig, axes = plt.subplots(len(sets), len(ms), figsize=(7.0, 1.75 * len(sets)), squeeze=False)
    for i, d in enumerate(sets):
        ds = data.load(d)
        for j, m in enumerate(ms):
            ax = axes[i, j]
            r = idx[(d, m)].get(None if m in DET else 0)
            if r is None or "labels" not in r:
                ax.axis("off")
                continue
            lab = np.array(r["labels"])
            ax.scatter(ds.X[:, 0], ds.X[:, 1], c=lab, s=3, cmap="tab10", vmin=0, vmax=9, lw=0)
            if m == "dmep" and r.get("medoid_data_indices"):
                med_i = np.array(r["medoid_data_indices"])
                ax.scatter(ds.X[med_i, 0], ds.X[med_i, 1], marker="*", s=70, c="k", edgecolors="w", lw=0.5)
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"{NAME[m].replace('$_k$', '')}: ARI {r['ari']:.2f}, $k$={r['k']}", fontsize=7)
            if j == 0:
                ax.set_ylabel(PRETTY[d])
    fig.tight_layout()
    fig.savefig(FIG / "partitions.pdf"); fig.savefig(FIG / "partitions.svg")
    plt.close(fig)

    # boxplots of ARI over the 30 seeds
    sets = [d for d in ["moons_noisy", "circles_noisy", "spirals", "breast_cancer", "banknote", "digits"]
            if d in datasets]
    ms_free = ["dmep", "sdps", "random_search", "dynmsc_geo", "kmeanspp_ksel", "woa_ksel", "dynmsc_euclid"]
    ms = ms_free + ["dmep_true_k", "kmeanspp_true_k", "fasterpam_true_k", "woa_true_k", "spectral_true_k"]
    fig, axes = plt.subplots(2, 3, figsize=(7.0, 4.2), sharey=False)
    for ax, d in zip(axes.ravel(), sets):
        data_ = [vals(idx, d, m) for m in ms]
        keep = [(m, v) for m, v in zip(ms, data_) if v is not None]
        bp = ax.boxplot([v for _, v in keep], widths=0.6, patch_artist=True, showfliers=True,
                        flierprops=dict(markersize=2), medianprops=dict(color="k", lw=1))
        for patch, (m, _) in zip(bp["boxes"], keep):
            patch.set_facecolor("#1f4e9c" if m.startswith("dmep") else ("#d97706" if m == "sdps" else
                                ("#93c5fd" if m.startswith("dynmsc") else "#cfcfcf")))
            patch.set_linewidth(0.6)
        ax.set_xticks(range(1, len(keep) + 1))
        ax.set_xticklabels([NAME[m].replace("$_s$", "-s").replace("$_k$", "-k") for m, _ in keep], rotation=70,
                           fontsize=6)
        ax.axvline(sum(m in ms_free for m, _ in keep) + 0.5, color="k", lw=0.5, ls=":")
        for m in ("dbscan", "hdbscan", "dpc_true_k"):
            v = vals(idx, d, m)
            if v is not None:
                ax.axhline(v[0], lw=1.4, ls=(0, (4, 2)), color={"dbscan": "#b91c1c", "hdbscan": "#15803d",
                                                                "dpc_true_k": "#7e22ce"}[m], label=NAME[m], zorder=0)
        ax.set_title(PRETTY[d]); ax.grid(alpha=0.3, lw=0.5, axis="y")
    axes[0, 0].set_ylabel("ARI (30 seeds)"); axes[1, 0].set_ylabel("ARI (30 seeds)")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, fontsize=7)
    fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(FIG / "boxplots.pdf"); fig.savefig(FIG / "boxplots.svg"); plt.close(fig)

    # step-size trajectories
    sets = [d for d in ["moons", "circles_noisy", "breast_cancer", "pendigits"] if d in datasets]
    fig, ax = plt.subplots(figsize=(3.4, 2.2))
    for d in sets:
        S = np.array([idx[(d, "dmep")][s]["extra"]["sigma_mean"] for s in SEEDS if s in idx[(d, "dmep")]])
        ax.plot(np.arange(S.shape[1]), np.median(S, axis=0), lw=1.2, label=PRETTY[d])
    ax.set_xlabel("generation"); ax.set_ylabel(r"mean $\sigma$ of the parents")
    ax.set_ylim(0.8, None)
    ax.grid(alpha=0.3, lw=0.5); ax.legend(frameon=False, fontsize=6.5, ncol=2, loc="lower center")
    fig.tight_layout(); fig.savefig(FIG / "sigma.pdf"); plt.close(fig)

    # scaling
    if scaling_csv.exists():
        rows = list(csv.DictReader(scaling_csv.open()))
        by = defaultdict(list)
        for r in rows:
            by[(r["method"], int(r["n"]))].append((float(r["seconds"]), float(r["extra_rss_mb"])))
        fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))
        for m in ["dmep", "sdps", "kmeanspp_true_k", "woa_true_k", "fasterpam_true_k", "dpc_true_k",
                  "spectral_true_k", "hdbscan"]:
            ns = sorted(n for (mm, n) in by if mm == m)
            if not ns:
                continue
            t = [np.median([x[0] for x in by[(m, n)]]) for n in ns]
            mem = [max(1.0, np.median([x[1] for x in by[(m, n)]])) for n in ns]
            st = dict(lw=2.0) if m == "dmep" else dict(lw=1.0)
            axes[0].loglog(ns, t, marker="o", ms=3, label=NAME[m], **st)
            axes[1].loglog(ns, mem, marker="o", ms=3, label=NAME[m], **st)
        axes[0].set_xlabel("$N$"); axes[0].set_ylabel("wall time (s)")
        axes[1].set_xlabel("$N$"); axes[1].set_ylabel("extra peak memory (MB)")
        from matplotlib.ticker import NullFormatter
        all_n = sorted({n for (_, n) in by})
        for a in axes:
            a.grid(alpha=0.3, lw=0.5, which="both")
            a.set_xticks(all_n)
            a.set_xticklabels([f"{n // 1000}k" for n in all_n])
            a.xaxis.set_minor_formatter(NullFormatter())
        h, l = axes[0].get_legend_handles_labels()
        fig.legend(h, l, loc="lower center", ncol=8, frameon=False, fontsize=6.5)
        fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(FIG / "scaling.pdf"); fig.savefig(FIG / "scaling.svg"); plt.close(fig)


# ------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(RUNS))
    ap.add_argument("--no-figures", action="store_true")
    args = ap.parse_args(argv)
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    idx, datasets, n_of = load(Path(args.runs))
    out = {"datasets": datasets, "n_records": sum(len(v) for v in idx.values())}
    out["ari_free"] = quality_table(idx, datasets, FREE, "dmep", "ari",
                                    r"ARI of the methods that are \emph{not} told the number of clusters. "
                                    r"\textit{Components}: connected components of the kNN graph, a diagnostic "
                                    r"(not a competitor) showing what graph connectivity alone achieves.",
                                    "tab:ari_free", TAB / "ari_free.tex", diag="cc_diagnostic")
    out["ari_truek"] = quality_table(idx, datasets, TRUEK, "dmep_true_k", "ari",
                                     r"ARI of the methods that are \emph{given} the true number of clusters, "
                                     r"including DM-EP$_k$ (DM-EP with $k$ fixed, no birth/death).",
                                     "tab:ari_truek", TAB / "ari_truek.tex")
    out["nmi_free"] = quality_table(idx, datasets, FREE, "dmep", "nmi", r"NMI of the methods not told $k$.",
                                    "tab:nmi_free", TAB / "nmi_free.tex")
    out["nmi_truek"] = quality_table(idx, datasets, TRUEK, "dmep_true_k", "nmi",
                                     r"NMI of the methods given the true $k$.", "tab:nmi_truek", TAB / "nmi_truek.tex")
    out["ari_unified"] = quality_table(idx, datasets, UNIFIED, "dmep", "ari",
                                       r"ARI of DM-EP (not told $k$) against all eleven baselines in one comparison; FasterPAM, DPC and spectral clustering are told the true $k$. Markers, W/T/L and ranks as in Table~\ref{tab:ari_free}.",
                                       "tab:ari_unified", TAB / "ari_unified.tex")
    out["nmi_unified"] = quality_table(idx, datasets, UNIFIED, "dmep", "nmi",
                                       r"NMI of DM-EP (not told $k$) against all eleven baselines in one comparison; FasterPAM, DPC and spectral clustering are told the true $k$. Markers, W/T/L and ranks as in Table~\ref{tab:ari_free}.",
                                       "tab:nmi_unified", TAB / "nmi_unified.tex")
    out["sil_free"] = quality_table(idx, datasets, FREE, "dmep", "silhouette",
                                    r"Euclidean Silhouette (the internal score required by the topic) of the methods "
                                    r"not told $k$. It rewards compact, convex groups and is not a measure of "
                                    r"non-convex recovery.", "tab:sil_free", TAB / "sil_free.tex")
    out["sil_truek"] = quality_table(idx, datasets, TRUEK, "dmep_true_k", "silhouette",
                                     r"Euclidean Silhouette of the methods given the true $k$.", "tab:sil_truek",
                                     TAB / "sil_truek.tex")
    out["kfound_exact"] = kfound_table(idx, datasets, TAB / "kfound.tex")
    out["optim"] = optimiser_table(idx, datasets, TAB / "optim.tex")
    out["ablation"] = ablation_table(idx, datasets, TAB / "ablation.tex")
    ablation_p_table(idx, datasets, "f", TAB / "ablation_p_f.tex")
    ablation_p_table(idx, datasets, "ari", TAB / "ablation_p_ari.tex")
    out["sens"], out["sens_wtl"] = sensitivity_table(idx, datasets, TAB / "sens.tex")
    out["misspec"] = misspec_analysis(idx, datasets)
    misspec_table(out["misspec"], datasets, TAB / "misspec.tex")
    runtime_table(idx, datasets, TAB / "time.tex")
    out["scaling"] = scaling_table(ROOT / "results" / "scaling.csv", TAB / "scaling.tex")
    out["speed"] = speed_analysis(idx, datasets)
    out["stats"] = stats_summary_table(out, TAB / "stats.tex")
    out["components_solved"] = [d for d in datasets
                                if (v := vals(idx, d, "cc_diagnostic")) is not None and v[0] >= 0.95]
    if not args.no_figures:
        figures(idx, datasets, ROOT / "results" / "scaling.csv")
        stats_figures(out)
        sensitivity_figure(idx, datasets)
    SUMMARY.write_text("```json\n" + json.dumps(out, indent=1, default=str) + "\n```\n")
    print(f"{out['n_records']} records, {len(datasets)} datasets -> {TAB}, {FIG}, {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
