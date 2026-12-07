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
        "dynmsc_euclid": "DynMSC", "dynmsc_geo": "DynMSC$_g$"}
FREE = ["dmep", "sdps", "random_search", "dynmsc_geo", "kmeanspp_ksel", "woa_ksel", "dynmsc_euclid", "dbscan",
        "hdbscan"]
TRUEK = ["dmep_true_k", "kmeanspp_true_k", "fasterpam_true_k", "dpc_true_k", "woa_true_k", "spectral_true_k"]
DET = {"dbscan", "hdbscan", "dpc_true_k", "cc_diagnostic"}
SAME_F = ["dmep", "dmep_true_k", "sdps", "random_search", "dmep_no_sa", "dmep_blind_move", "dmep_blind_birth",
          "dmep_no_struct", "dmep_all_points", "dmep_no_filter"]       # same graph, so f values are comparable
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
ABL = ["dmep_no_sa", "dmep_blind_move", "dmep_blind_birth", "dmep_no_struct", "dmep_all_points", "dmep_no_filter"]
SENS = ["dmep_K5", "dmep", "dmep_K15", "dmep_K20", "dmep_p1"]


# ---------------------------------------------------------------------------------------------------------- data
LEGACY = ROOT / "results" / "runs_legacy"
# DynMSC, added after the main run by experiments/dynmsc_baseline.py (same seeds, same data; its own folder so the
# code hash of the main records stays valid).
EXTRA = ROOT / "results" / "runs_dynmsc"


def load(runs: Path):
    """Records of this code version; missing (dataset, method, seed) cells are filled from results/runs_legacy
    (the team's earlier run of the identical code, used only for Pendigits WOA-kMedoids_s and K-Means++_s seeds
    7-29, after seeds 0-6 were re-run here and reproduced k, ARI and the label hash exactly)."""
    idx = defaultdict(dict)
    n_of = {}
    for src, legacy in ((Path(runs), False), (EXTRA, False), (LEGACY, True)):
        for p in sorted(src.glob("*/*.json")):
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
Q05 = {2: 1.960, 3: 2.343, 4: 2.569, 5: 2.728, 6: 2.850, 7: 2.949, 8: 3.031, 9: 3.102, 10: 3.164}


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
        foot += f" Friedman test over the {len(complete)} datasets: $p={fried_p:.2g}$."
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
                cells.append(f"{int(np.median(v))} [{int(v.min())}, {int(v.max())}]")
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


def ablation_table(idx, datasets, path):
    rows, summary = [], {}
    base_ari = np.array([med(vals(idx, d, "dmep")) for d in datasets])
    for m in ABL:
        ds = [d for d in datasets if vals(idx, d, m) is not None]
        c_f, _ = compare(idx, ds, "dmep", m, "f", higher_better=False)
        c_a, _ = compare(idx, ds, "dmep", m, "ari")
        gap = []
        for d in ds:
            fstar = fstar_of(idx, d)
            gap.append((np.mean(vals(idx, d, m, "f")) - fstar) / abs(fstar) * 100.0)
        ari = np.array([med(vals(idx, d, m)) for d in ds])
        b = np.array([med(vals(idx, d, "dmep")) for d in ds])
        cf, ca = list(c_f.values()), list(c_a.values())
        summary[m] = {"n": len(ds), "f_wtl": (cf.count("+"), cf.count("="), cf.count("-")),
                      "ari_wtl": (ca.count("+"), ca.count("="), ca.count("-")), "mean_gap": float(np.mean(gap)),
                      "mean_ari": float(np.mean(ari)), "mean_ari_dmep": float(np.mean(b)),
                      "per_dataset_ari": {d: float(a) for d, a in zip(ds, ari)}}
        rows.append(f"{NAME[m]} & {len(ds)} & {np.mean(gap):.2f} & {cf.count('+')}/{cf.count('=')}/{cf.count('-')} & "
                    f"{np.mean(ari):.3f} ({np.mean(b):.3f}) & {ca.count('+')}/{ca.count('=')}/{ca.count('-')} \\\\")
    gap_d = []
    for d in datasets:
        fstar = fstar_of(idx, d)
        gap_d.append((np.mean(vals(idx, d, "dmep", "f")) - fstar) / abs(fstar) * 100.0)
    lines = [r"\begin{table}[t]", r"\caption{Ablation of DM-EP. Gap: mean optimality gap on $f$ (\%) over the "
             r"datasets, relative to the best value found on DM-EP's candidate pool (DM-EP itself: "
             + f"{np.mean(gap_d):.2f}" + r"\%); the last two variants search a larger candidate set, so their gap can "
             r"be negative. W/T/L: datasets where full DM-EP is "
             r"significantly better / not different / worse than the variant (Wilcoxon, Holm). ARI: mean over datasets "
             r"of the median ARI, with full DM-EP on the same datasets in brackets.}\label{tab:ablation}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lrrcrc@{}}", r"\toprule",
             r"Variant & sets & gap & W/T/L on $f$ & ARI (DM-EP) & W/T/L on ARI \\", r"\midrule", *rows,
             r"\botrule", r"\end{tabular}", r"\end{table}"]
    write_tex(path, lines)
    summary["dmep_gap"] = float(np.mean(gap_d))
    return summary


def sensitivity_table(idx, datasets, path):
    cmp = {m: compare(idx, datasets, "dmep", m, "ari")[0] for m in SENS if m != "dmep"}
    lines = [r"\begin{table}[t]", r"\caption{Sensitivity of DM-EP to the graph: neighbourhood size $K$ (default 10) "
             r"and Fermat exponent $p$ (default 2; $p=1$ gives plain edge lengths). Median ARI over 30 seeds; "
             r"markers compare the default with each setting as in Table~\ref{tab:ari_free}.}\label{tab:sens}",
             r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lccccc@{}}",
             r"\toprule", r"Dataset & $K=5$ & $K=10$ & $K=15$ & $K=20$ & $p=1$ \\", r"\midrule"]
    summ = {}
    for d in datasets:
        cells = []
        for m in SENS:
            v = med(vals(idx, d, m))
            s = fmt(v)
            if m != "dmep" and d in cmp[m]:
                s += {"+": r"$^{+}$", "-": r"$^{-}$", "=": r"$^{\approx}$"}[cmp[m][d]]
            cells.append(s)
            summ.setdefault(m, {})[d] = v
        lines.append(PRETTY[d] + " & " + " & ".join(cells) + r" \\")
    wt = []
    for m in SENS:
        if m == "dmep":
            wt.append("--")
            continue
        c = list(cmp[m].values())
        wt.append(f"{c.count('+')}/{c.count('=')}/{c.count('-')}")
    lines += [r"\midrule", "W/T/L of $K=10,p=2$ & " + " & ".join(wt) + r" \\", r"\botrule", r"\end{tabular}",
              r"\end{table}"]
    write_tex(path, lines)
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
    out["sens"], out["sens_wtl"] = sensitivity_table(idx, datasets, TAB / "sens.tex")
    out["misspec"] = misspec_analysis(idx, datasets)
    misspec_table(out["misspec"], datasets, TAB / "misspec.tex")
    runtime_table(idx, datasets, TAB / "time.tex")
    out["scaling"] = scaling_table(ROOT / "results" / "scaling.csv", TAB / "scaling.tex")
    out["speed"] = speed_analysis(idx, datasets)
    out["components_solved"] = [d for d in datasets
                                if (v := vals(idx, d, "cc_diagnostic")) is not None and v[0] >= 0.95]
    if not args.no_figures:
        figures(idx, datasets, ROOT / "results" / "scaling.csv")
    SUMMARY.write_text("```json\n" + json.dumps(out, indent=1, default=str) + "\n```\n")
    print(f"{out['n_records']} records, {len(datasets)} datasets -> {TAB}, {FIG}, {SUMMARY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
