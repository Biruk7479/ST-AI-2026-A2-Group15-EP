#!/usr/bin/env python
"""Task 5b: results tables, Wilcoxon tests, boxplots and SVG convergence plots, from the run logs only.

    python analysis/make_results.py                         # reads results/runs, writes results/tables, results/figures
    python analysis/make_results.py --runs results/runs_test --allow-incomplete --no-figures

Every number comes from the records written by experiments/run_all.py. Nothing is typed in, nothing is tuned.
  - summary_by_dataset.csv   median, quartiles, mean, std, min, max of ARI and NMI, k statistics, seconds, per (dataset, method)
  - wilcoxon_ari.csv         SDPS vs each baseline on ARI, paired by seed, two-sided, Holm across datasets (per baseline)
  - wilcoxon_fitness.csv     SDPS vs random search on the final best fitness (same objective, same budget; lower is better)
  - sdps_vs_deterministic.csv  descriptive: share of SDPS seeds above / equal / below DBSCAN's and the components' single ARI
  - summary.md               readable tables built from the CSVs
  - boxplot_ari_<dataset>.svg, convergence_<dataset>.svg
Methods' own-metric silhouettes are never compared across methods; only SDPS vs random search share an objective.
Exit code 2 if a seeded (dataset, method) does not have all 30 seeds (override: --allow-incomplete).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
STOCHASTIC = ["sdps", "random_search", "kmeanspp_true_k", "kmeanspp_ksel", "woa_true_k", "woa_ksel"]
DETERMINISTIC = ["dbscan", "cc_diagnostic"]
BASELINES = ["random_search", "kmeanspp_true_k", "kmeanspp_ksel", "woa_true_k", "woa_ksel"]
SHORT = {"sdps": "SDPS", "random_search": "random", "kmeanspp_true_k": "KM++ true k", "kmeanspp_ksel": "KM++ sel k",
         "woa_true_k": "WOA true k", "woa_ksel": "WOA sel k", "dbscan": "DBSCAN", "cc_diagnostic": "components"}
SEEDS = list(range(30))
ALPHA = 0.05


# ---- loading ------------------------------------------------------------------------------------------------
def load_records(runs: Path) -> tuple[list, int]:
    recs, bad = [], 0
    for p in sorted(Path(runs).glob("*/*.json")):
        try:
            r = json.loads(p.read_text())
            assert "ari" in r and "method" in r and "dataset" in r
            recs.append(r)
        except (OSError, ValueError, AssertionError):
            bad += 1
    return recs, bad


def build_index(recs: list) -> dict:
    """(dataset, method) -> {seed: record}; deterministic methods use the key None."""
    idx = defaultdict(dict)
    for r in recs:
        idx[(r["dataset"], r["method"])][r["seed"]] = r
    return idx


def datasets_of(recs: list) -> list:
    size = {}
    for r in recs:
        size[r["dataset"]] = r["n"]
    return sorted(size, key=lambda d: (size[d], d))


def missing_seeds(idx: dict, datasets: list) -> list:
    out = []
    for d in datasets:
        for m in STOCHASTIC:
            have = set(idx.get((d, m), {}))
            out += [(d, m, s) for s in SEEDS if s not in have]
    return out


def provenance(recs: list) -> dict:
    keys = {"commit": set(), "code_tree": set(), "defaults_hash": set(), "sklearn": set(), "numpy": set(), "python": set()}
    for r in recs:
        m = r["meta"]
        keys["commit"].add(m["git"]["commit"][:10])
        for k in ("code_tree", "defaults_hash", "sklearn", "numpy", "python"):
            keys[k].add(m.get(k))
        if m["git"].get("dirty"):
            keys.setdefault("dirty_records", set()).add(r["dataset"])
    return {k: sorted(map(str, v)) for k, v in keys.items()}


# ---- statistics ---------------------------------------------------------------------------------------------
def describe(x) -> dict:
    x = np.asarray(x, dtype=float)
    q25, med, q75 = np.percentile(x, [25, 50, 75])
    return {"n": int(x.size), "median": float(med), "q25": float(q25), "q75": float(q75), "mean": float(x.mean()),
            "std": float(x.std(ddof=1)) if x.size > 1 else 0.0, "min": float(x.min()), "max": float(x.max())}


def holm(p: list) -> list:
    """Holm-Bonferroni adjusted p-values, same order as the input."""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    m = p.size
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj.tolist()


def paired_wilcoxon(a, b) -> dict:
    """Two-sided Wilcoxon signed-rank on paired samples a, b (zero differences dropped, scipy zero_method 'wilcox').

    Effect size: matched-pairs rank-biserial correlation (R+ - R-) / (R+ + R-), positive when a > b.
    If every difference is zero the test is undefined: p = 1 and effect 0, flagged in `note`.
    """
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    nz = d[d != 0]
    out = {"n": int(d.size), "n_nonzero": int(nz.size), "median_diff": float(np.median(d)), "note": ""}
    if nz.size == 0:
        return {**out, "W": float("nan"), "p": 1.0, "rank_biserial": 0.0, "note": "all differences zero"}
    res = wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
    ranks = rankdata(np.abs(nz))
    rp, rm = float(ranks[nz > 0].sum()), float(ranks[nz < 0].sum())
    return {**out, "W": float(res.statistic), "p": float(res.pvalue), "rank_biserial": (rp - rm) / (rp + rm)}


def aligned(idx: dict, d: str, m1: str, m2: str, getter) -> tuple[np.ndarray, np.ndarray]:
    r1, r2 = idx.get((d, m1), {}), idx.get((d, m2), {})
    seeds = sorted(set(r1) & set(r2))
    return np.array([getter(r1[s]) for s in seeds]), np.array([getter(r2[s]) for s in seeds])


def wilcoxon_table(idx: dict, datasets: list, getter, baselines: list, ref: str = "sdps") -> list:
    """One row per (baseline, dataset); Holm across datasets within each baseline."""
    rows = []
    for b in baselines:
        part = []
        for d in datasets:
            a, c = aligned(idx, d, ref, b, getter)
            if a.size == 0:
                continue
            t = paired_wilcoxon(a, c)
            part.append({"dataset": d, "baseline": b, "ref_median": float(np.median(a)),
                         "baseline_median": float(np.median(c)), **t})
        for row, ph in zip(part, holm([r["p"] for r in part])):
            row["p_holm"] = ph
            row["significant"] = bool(ph < ALPHA)
        rows += part
    return rows


def final_fitness(r: dict) -> float:
    return float(r["best_so_far"][-1])


def summary_rows(idx: dict, datasets: list) -> list:
    rows = []
    for d in datasets:
        for m in STOCHASTIC + DETERMINISTIC:
            recs = list(idx.get((d, m), {}).values())
            if not recs:
                continue
            ari, nmi = describe([r["ari"] for r in recs]), describe([r["nmi"] for r in recs])
            ks = np.array([r["k"] for r in recs])
            kt = recs[0]["k_true"]
            row = {"dataset": d, "method": m, "n": recs[0]["n"], "n_runs": len(recs), "k_true": kt}
            row |= {f"ari_{k}": v for k, v in ari.items() if k != "n"}
            row |= {f"nmi_{k}": v for k, v in nmi.items() if k in ("median", "q25", "q75")}
            row |= {"k_median": float(np.median(ks)), "k_min": int(ks.min()), "k_max": int(ks.max()),
                    "k_equals_true_rate": float(np.mean(ks == kt)),
                    "seconds_median": float(np.median([r["seconds"] for r in recs]))}
            rows.append(row)
    return rows


def deterministic_rows(idx: dict, datasets: list) -> list:
    rows = []
    for d in datasets:
        sd = [r["ari"] for r in idx.get((d, "sdps"), {}).values()]
        for m in DETERMINISTIC:
            ref = idx.get((d, m), {}).get(None)
            if ref is None or not sd:
                continue
            sd_arr = np.array(sd)
            rows.append({"dataset": d, "reference": m, "reference_ari": ref["ari"], "reference_k": ref["k"],
                         "sdps_median_ari": float(np.median(sd_arr)), "n_seeds": len(sd),
                         "sdps_above": int((sd_arr > ref["ari"]).sum()), "sdps_equal": int((sd_arr == ref["ari"]).sum()),
                         "sdps_below": int((sd_arr < ref["ari"]).sum())})
    return rows


# ---- output -------------------------------------------------------------------------------------------------
def write_csv(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    cols = list(rows[0])
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


def _cell(row) -> str:
    if row is None:
        return ""
    if row["n_runs"] == 1:
        return f"{row['ari_median']:.3f}"
    return f"{row['ari_median']:.3f} [{row['ari_q25']:.3f}, {row['ari_q75']:.3f}]"


def markdown(summary: list, wil_ari: list, wil_fit: list, det: list, prov: dict, n_recs: int, datasets: list) -> str:
    by = {(r["dataset"], r["method"]): r for r in summary}
    L = ["# Results summary (generated by analysis/make_results.py; every number is from the run logs)", "",
         f"- records read: {n_recs}; commits {prov['commit']}; code tree {prov['code_tree']}; defaults hash "
         f"{prov['defaults_hash']}; sklearn {prov['sklearn']}, numpy {prov['numpy']}, python {prov['python']}",
         "- ARI: median [Q1, Q3] over seeds 0-29 (one value for the deterministic methods DBSCAN and components).",
         "- Wilcoxon: two-sided signed-rank, paired by seed, Holm across datasets within each comparison, alpha 0.05.", "",
         "## ARI by dataset and method", "",
         "| dataset | N | k true | " + " | ".join(SHORT[m] for m in STOCHASTIC + DETERMINISTIC) + " |",
         "|---|---|---|" + "---|" * len(STOCHASTIC + DETERMINISTIC)]
    for d in datasets:
        any_row = next(by[(d, m)] for m in STOCHASTIC + DETERMINISTIC if (d, m) in by)
        L.append(f"| {d} | {any_row['n']} | {any_row['k_true']} | " +
                 " | ".join(_cell(by.get((d, m))) for m in STOCHASTIC + DETERMINISTIC) + " |")
    L += ["", "## Selected k (median [min, max]) vs true k", "",
          "| dataset | k true | " + " | ".join(SHORT[m] for m in STOCHASTIC + DETERMINISTIC) + " |",
          "|---|---|" + "---|" * len(STOCHASTIC + DETERMINISTIC)]
    for d in datasets:
        kt = next(by[(d, m)] for m in STOCHASTIC + DETERMINISTIC if (d, m) in by)["k_true"]
        L.append(f"| {d} | {kt} | " + " | ".join(
            (f"{by[(d, m)]['k_median']:g} [{by[(d, m)]['k_min']}, {by[(d, m)]['k_max']}]" if (d, m) in by else "")
            for m in STOCHASTIC + DETERMINISTIC) + " |")
    L += ["", "## SDPS vs each baseline on ARI: datasets where the Holm-adjusted p < 0.05", "",
          "| baseline | SDPS significantly higher | SDPS significantly lower | not significant | datasets |",
          "|---|---|---|---|---|"]
    for b in BASELINES:
        rows = [r for r in wil_ari if r["baseline"] == b]
        hi = [r["dataset"] for r in rows if r["significant"] and r["median_diff"] > 0]
        lo = [r["dataset"] for r in rows if r["significant"] and r["median_diff"] < 0]
        ns = len(rows) - len(hi) - len(lo)
        L.append(f"| {SHORT[b]} | {len(hi)}: {', '.join(hi) or '-'} | {len(lo)}: {', '.join(lo) or '-'} | {ns} | {len(rows)} |")
    L += ["", "(A significant row with a median difference of exactly 0 is counted in neither column.)", "",
          "## SDPS vs random search on the final fitness (lower is better)", "",
          "| dataset | SDPS median f | random median f | median diff | p | p Holm | rank-biserial | note |", "|---|---|---|---|---|---|---|---|"]
    for r in wil_fit:
        L.append(f"| {r['dataset']} | {r['ref_median']:.4f} | {r['baseline_median']:.4f} | {r['median_diff']:+.4f} | "
                 f"{r['p']:.3g} | {r['p_holm']:.3g} | {r['rank_biserial']:+.2f} | {r['note']} |")
    better = sum(1 for r in wil_fit if r["significant"] and r["median_diff"] < 0)
    worse = sum(1 for r in wil_fit if r["significant"] and r["median_diff"] > 0)
    L += ["", f"SDPS has a significantly lower final f than random search on {better} of {len(wil_fit)} datasets "
              f"(significantly higher on {worse}).", "",
          "## SDPS ARI against the single ARI of DBSCAN and of the components diagnostic (descriptive, no test)", "",
          "| dataset | reference | reference ARI | reference k | SDPS median ARI | seeds above / equal / below |", "|---|---|---|---|---|---|"]
    for r in det:
        L.append(f"| {r['dataset']} | {SHORT[r['reference']]} | {r['reference_ari']:.3f} | {r['reference_k']} | "
                 f"{r['sdps_median_ari']:.3f} | {r['sdps_above']} / {r['sdps_equal']} / {r['sdps_below']} |")
    return "\n".join(L) + "\n"


# ---- figures ------------------------------------------------------------------------------------------------
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    matplotlib.rcParams["svg.hashsalt"] = "sdps"
    matplotlib.rcParams["svg.fonttype"] = "none"
    return plt


def boxplot_ari(idx: dict, d: str, path: Path) -> None:
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.5, 4))
    data = [[r["ari"] for r in idx[(d, m)].values()] for m in STOCHASTIC if (d, m) in idx]
    labels = [SHORT[m] for m in STOCHASTIC if (d, m) in idx]
    ax.boxplot(data, tick_labels=labels, showmeans=False)
    for m, ls in zip(DETERMINISTIC, ("--", ":")):
        ref = idx.get((d, m), {}).get(None)
        if ref is not None:
            ax.axhline(ref["ari"], linestyle=ls, color="gray", label=f"{SHORT[m]} (k={ref['k']}): {ref['ari']:.2f}")
    r0 = next(iter(idx[(d, "sdps")].values()))
    ax.set_title(f"{d}  (N={r0['n']}, true k={r0['k_true']}, {len(data[0])} seeds)")
    ax.set_ylabel("ARI")
    ax.set_ylim(min(-0.1, ax.get_ylim()[0]), 1.05)
    ax.legend(loc="lower right", fontsize=8)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(path, format="svg", metadata={"Date": None})
    plt.close(fig)


def convergence_plot(idx: dict, d: str, path: Path) -> None:
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for m, color in (("sdps", "tab:blue"), ("random_search", "tab:orange")):
        runs = idx.get((d, m), {})
        if not runs:
            continue
        curves = np.array([r["best_so_far"] for r in runs.values()], dtype=float)
        g = np.arange(curves.shape[1])
        q25, q50, q75 = np.percentile(curves, [25, 50, 75], axis=0)
        ax.plot(g, curves.mean(axis=0), color=color, label=f"{SHORT[m]} mean")
        ax.fill_between(g, q25, q75, color=color, alpha=0.2, label=f"{SHORT[m]} 25-75%")
    ax.set_xlabel("generation (random search: batch of P samples)")
    ax.set_ylabel("best-so-far fitness f (lower is better)")
    ax.set_title(f"{d}: SDPS vs random search, same fitness and budget")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, format="svg", metadata={"Date": None})
    plt.close(fig)


# ---- main ---------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default=str(ROOT / "results" / "runs"))
    ap.add_argument("--tables", default=str(ROOT / "results" / "tables"))
    ap.add_argument("--figures", default=str(ROOT / "results" / "figures"))
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--no-figures", action="store_true")
    args = ap.parse_args(argv)

    recs, bad = load_records(Path(args.runs))
    if not recs:
        print(f"no records in {args.runs}")
        return 1
    idx, datasets = build_index(recs), datasets_of(recs)
    miss = missing_seeds(idx, datasets)
    print(f"{len(recs)} records ({bad} unreadable), {len(datasets)} datasets, {len(miss)} missing seeded runs")
    if miss and not args.allow_incomplete:
        print("INCOMPLETE, first missing:", miss[:10], "(use --allow-incomplete to go on)")
        return 2
    prov = provenance(recs)
    if len(prov["code_tree"]) > 1 or len(prov["defaults_hash"]) > 1:
        print("WARNING: records come from more than one code version or defaults:", prov)

    summary = summary_rows(idx, datasets)
    wil_ari = wilcoxon_table(idx, datasets, lambda r: r["ari"], BASELINES)
    wil_fit = wilcoxon_table(idx, datasets, final_fitness, ["random_search"])
    det = deterministic_rows(idx, datasets)
    t = Path(args.tables)
    write_csv(t / "summary_by_dataset.csv", summary)
    write_csv(t / "wilcoxon_ari.csv", wil_ari)
    write_csv(t / "wilcoxon_fitness.csv", wil_fit)
    write_csv(t / "sdps_vs_deterministic.csv", det)
    (t / "summary.md").write_text(markdown(summary, wil_ari, wil_fit, det, prov, len(recs), datasets))
    if not args.no_figures:
        f = Path(args.figures)
        f.mkdir(parents=True, exist_ok=True)
        for d in datasets:
            if (d, "sdps") in idx:
                boxplot_ari(idx, d, f / f"boxplot_ari_{d}.svg")
                convergence_plot(idx, d, f / f"convergence_{d}.svg")
    print(f"wrote {t}/ (summary.md and 4 CSV files)" + ("" if args.no_figures else f" and {args.figures}/ (2 SVG per dataset)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())