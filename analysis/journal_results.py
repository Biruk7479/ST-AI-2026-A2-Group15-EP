"""Tables, figures and number macros of the journal version, from results/suite and results/big_scaling.csv."""
import glob, json, sys
from pathlib import Path
import numpy as np
from scipy.stats import friedmanchisquare, rankdata, studentized_range, wilcoxon
ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / "paper/journal"; TAB, FIG = OUT / "tables", OUT / "figures"
FREE = ["dmep", "sdps", "random_search", "plain", "hdbscan", "dbscan", "optics", "classix", "kmeans_sil", "gmm_bic", "eigengap", "acde", "acpso"]
TOLD = ["dmep_true_k", "genie_k", "spectral_k", "dpc_k", "dpc_knn_k", "snn_dpc_k", "fasterpam_k", "kernel_kmed_k", "kmeans_k"]
ABL = ["dmep", "no_valley", "no_overlap", "no_split", "no_mutual", "fixed_nmin", "plain"]
NAME = dict(dmep="DM-EP", sdps="Swarm (SDPS)", random_search="Random search", plain="DM-EP, plain objective", hdbscan="HDBSCAN", dbscan="DBSCAN", optics="OPTICS", classix="CLASSIX", kmeans_sil="K-Means + silhouette", gmm_bic="GMM + BIC", eigengap="Spectral + eigengap", acde="ACDE", acpso="ACPSO", dmep_true_k="DM-EP$_k$", genie_k="Genie", spectral_k="Spectral", dpc_k="DPC", dpc_knn_k="DPC-KNN", snn_dpc_k="SNN-DPC", fasterpam_k="FasterPAM", kernel_kmed_k="Kernel $k$-medoids", kmeans_k="K-Means++", no_valley="no Overlap, no Split", no_overlap="no Overlap", no_split="no Split", no_mutual="one-sided links not charged", fixed_nmin="fixed $n_{\\min}$")
DEV = ["iris", "wine", "seeds", "breast_cancer", "banknote", "digits", "pendigits", "blobs_convex", "blobs_mild", "blobs_hard", "moons", "moons_noisy", "circles", "circles_noisy", "spirals"]
PRET = dict(breast_cancer="WDBC", blobs_convex="Blobs-convex", blobs_mild="Blobs-mild", blobs_hard="Blobs-hard", moons_noisy="Moons-noisy", circles_noisy="Circles-noisy")
R = {}
for f in glob.glob(str(ROOT / "results/suite/*/*.json")):
    r = json.load(open(f)); q = R.setdefault(r["name"], {"N": r["N"], "d": r["d"], "k": r["k_ref"], "m": {}}); q["m"].update(r["m"])
med = lambda n, m, key="ari": float(np.median(R[n]["m"][m][key]))
def holm(p):
    o = np.argsort(p); a = np.empty(len(p)); c = 0
    for i, j in enumerate(o): c = max(c, (len(p) - i) * p[j]); a[j] = min(1, c)
    return a
def has(S, M): return [n for n in S if all(m in R[n]["m"] for m in M)]
def khit(n, m): return round(med(n, m, "k")) in R[n]["k"]
def block(S, M, key="ari"):
    A = np.round(np.array([[med(n, m, key) for m in M] for n in S]), 6); rk = np.array([rankdata(-a) for a in A]).mean(0); K = len(M)
    p = [1.0] + [wilcoxon(A[:, 0], A[:, j]).pvalue if np.any(A[:, 0] != A[:, j]) else 1.0 for j in range(1, K)]
    return A, rk, friedmanchisquare(*A.T).pvalue, studentized_range.ppf(.95, K, 1e6) / 2 ** .5 * (K * (K + 1) / 6 / len(S)) ** .5, np.r_[1, holm(np.array(p[1:]))]
fp = lambda p: "$<$0.001" if p < .001 else f"{p:.3f}"
def table(S, M, path, cap, lab, kcol=True):
    A, rk, fr, cd, p = block(S, M); B, rn, *_ = block(S, M, "nmi"); L = []
    for j in ([0] + list(1 + np.argsort(rk[1:]))):
        d = np.round(A[:, 0] - A[:, j], 6); w = "--" if j == 0 else f"{(d > .01).sum()}/{(abs(d) <= .01).sum()}/{(d < -.01).sum()}"
        L.append(f"{NAME[M[j]]} & {rk[j]:.2f} & {A[:, j].mean():.3f} & {np.median(A[:, j]):.3f} & {B[:, j].mean():.3f} & " + (f"{sum(khit(n, M[j]) for n in S)} & " if kcol else "") + f"{w} & {'--' if j == 0 else (chr(92)+'textbf{'+fp(p[j])+'}$^{'+('+' if d.mean() > 0 else '-')+'}$' if p[j] < .05 else fp(p[j]))} \\\\")
    cap = cap.replace("@FR", "$<0.001$" if fr < .001 else f"$={fr:.3f}$").replace("@CD", f"{cd:.2f}")
    k = " & $k$ found" if kcol else ""
    Path(path).write_text("\n".join([r"\begin{table}[!htbp]", rf"\caption{{{cap}}}\label{{{lab}}}", r"\centering\footnotesize\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}l" + "r" * (7 if kcol else 6) + "@{}}", r"\toprule", rf"Method & rank & mean ARI & median ARI & mean NMI{k} & W/T/L & $p$ \\", r"\midrule", *L, r"\botrule", r"\end{tabular}", r"\end{table}"]) + "\n")
    return A, rk, fr, cd, p
def main():
    TAB.mkdir(parents=True, exist_ok=True); FIG.mkdir(parents=True, exist_ok=True); H = sorted(n for n in R if "/" in n); mac = {}
    hf, ht, ha = has(H, FREE), has(H, TOLD), has(H, ABL); df = has(DEV, FREE + TOLD + ABL)
    print("held", len(H), "free", len(hf), "told", len(ht), "abl", len(ha), "dev", len(df))
    note = r"Rank: average ARI rank, 1 is best. W/T/L: datasets where DM-EP's median ARI is higher, within 0.01, or lower. $p$: Wilcoxon signed-rank test over datasets against DM-EP, Holm-adjusted; bold if below 0.05, with $^+$ if DM-EP is better on average and $^-$ if worse."
    A, rk, fr, cd, p = table(hf, FREE, TAB / "held_free.tex", rf"Held-out suite, {len(hf)} datasets, methods that must find $k$. {note} $k$ found: datasets where the median $k$ equals a reference value. Friedman $p$ @FR; Nemenyi critical difference @CD.", "tab:held_free")
    A2, rk2, fr2, cd2, p2 = table(ht, TOLD, TAB / "held_told.tex", rf"Held-out suite, {len(ht)} datasets with a reference $k\le30$, methods told $k$. Columns as in Table~\ref{{tab:held_free}}. Friedman $p$ @FR; critical difference @CD.", "tab:held_told", False)
    table(ha, ABL, TAB / "held_abl.tex", rf"Ablation of the objective on the held-out suite ({len(ha)} datasets). Columns as in Table~\ref{{tab:held_free}}; W/T/L and $p$ compare full DM-EP with the variant.", "tab:held_abl")
    # search comparison on the same objective
    L = []; 
    for m in ("sdps", "random_search"):
        w = t = l = 0; ps = []
        for n in hf:
            a, b = np.array(R[n]["m"]["dmep"]["f"]), np.array(R[n]["m"][m]["f"]); ps.append((wilcoxon(a, b).pvalue if np.any(abs(a - b) > 1e-9) else 1.0, np.median(b - a)))
        q = holm(np.array([x[0] for x in ps])); w = sum(a < .05 and x[1] > 0 for a, x in zip(q, ps)); l = sum(a < .05 and x[1] < 0 for a, x in zip(q, ps)); mac["F" + m[:2]] = f"{w}/{len(hf)-w-l}/{l}"
        dA = np.array([med(n, "dmep") - med(n, m) for n in hf]); mac["Same" + m[:2]] = int((abs(dA) <= .01).sum()); print(m, "f W/T/L", mac["F" + m[:2]], "same ARI", mac["Same" + m[:2]])
    # development table
    cols = ["plain", "dmep", "sdps", "random_search", "dmep_true_k", "hdbscan", "spectral_k", "genie_k"]; L = []
    for n in df:
        v = [med(n, c) for c in cols]; b = max(v); L.append(f"{PRET.get(n, n.capitalize())} & {R[n]['k'][0]} & " + " & ".join((rf"\textbf{{{x:.2f}}}" if x > b - .005 else f"{x:.2f}") + (f" ({med(n, c, 'k'):g})" if c in ("plain", "dmep") else "") for c, x in zip(cols, v)) + r" \\")
    L += [r"\midrule", "Mean & & " + " & ".join(f"{np.mean([med(n, c) for n in df]):.2f}" for c in cols) + r" \\"]
    (TAB / "dev.tex").write_text("\n".join([r"\begin{table}[!htbp]", r"\caption{Development sets: median ARI over 10 seeds; in brackets the median $k$ found. The constants of the density-valley objective were chosen on 14 of these sets (all but Pendigits), so this table shows fit, not evidence of generalisation. Spectral and Genie are told $k$.}\label{tab:dev}", r"\centering\scriptsize\setlength{\tabcolsep}{2pt}", r"\begin{tabular}{@{}lr" + "r" * len(cols) + "@{}}", r"\toprule", r" & & \multicolumn{2}{c}{DM-EP objective} & \multicolumn{2}{c}{new objective} & & & \multicolumn{2}{c}{told $k$} \\", r"Dataset & $k$ & plain & new & swarm & random & DM-EP$_k$ & HDBSCAN & Spectral & Genie \\", r"\midrule", *L, r"\botrule", r"\end{tabular}", r"\end{table}"]) + "\n")
    # supplement: everything per dataset
    parts = []
    for M, what, lab in ((FREE, "methods that find $k$", "tab:all_free"), (TOLD, "methods told $k$", "tab:all_told")):
        C = r"\toprule Dataset & $N$ & $d$ & $k$ & " + " & ".join(r"\rotatebox{90}{" + NAME[m] + "}" for m in M) + r" \\ \midrule"
        L = [f"{n.replace('_', chr(92) + '_')} & {R[n]['N']} & {R[n]['d']} & {'/'.join(map(str, sorted(set(R[n]['k']))))} & " + " & ".join(f"{med(n, m):.2f}" if m in R[n]["m"] else "--" for m in M) + r" \\" for n in H]
        parts.append(r"{\tiny\setlength{\tabcolsep}{2pt}\begin{longtable}{@{}lrrr" + "r" * len(M) + "@{}}\n\\caption{Median ARI on every held-out dataset, " + what + ".}\\label{" + lab + "}\\\\\n" + C + "\\endfirsthead\n" + C + "\\endhead\n" + "\n".join(L) + "\n\\botrule\\end{longtable}}\n")
    (TAB / "supp_all.tex").write_text("\n".join(parts))
    out = dict(free={m: [round(float(x), 4) for x in (rk[j], A[:, j].mean(), np.median(A[:, j]), p[j])] + [sum(khit(n, m) for n in hf)] for j, m in enumerate(FREE)}, fr=fr, cd=cd, told={m: [round(float(x), 4) for x in (rk2[j], A2[:, j].mean(), np.median(A2[:, j]), p2[j])] for j, m in enumerate(TOLD)}, fr2=fr2, cd2=cd2, mac=mac)
    fam = {}
    for n in hf: fam.setdefault(n.split("/")[0], []).append(n)
    out["family_mean"] = {g: {"n": len(v), **{m: round(float(np.mean([med(n, m) for n in v])), 3) for m in ("dmep", "plain", "hdbscan", "classix", "eigengap", "gmm_bic", "kmeans_sil")}} for g, v in fam.items()}
    out["worst"] = sorted((round(med(n, "dmep") - med(n, "plain"), 3), n, med(n, "dmep", "k"), R[n]["k"]) for n in hf)[:8]; out["best"] = sorted((round(med(n, "dmep") - med(n, "plain"), 3), n) for n in hf)[-8:]
    out["kbig"] = [int(sum(max(R[n]["k"]) > 30 for n in hf)), [round(float(np.mean([med(n, m) for n in hf if min(R[n]["k"]) >= 10])), 3) for m in ("dmep", "plain")], int(sum(min(R[n]["k"]) >= 10 for n in hf))]
    under = sum(round(med(n, "dmep", "k")) < min(R[n]["k"]) for n in hf); over = sum(round(med(n, "dmep", "k")) > max(R[n]["k"]) for n in hf); out["k_under_over"] = [int(under), int(over)]
    (ROOT / "results/tables/journal_summary.json").write_text(json.dumps(out, indent=1, default=str)); print(json.dumps(out, default=str))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9)); order = np.argsort(rk)
    ax[0].boxplot([A[:, j] for j in order], orientation="horizontal", widths=.6, showmeans=True, meanprops=dict(marker="D", ms=3.5, mfc="#d97706", mec="none"), medianprops=dict(color="#1f4e9c"), flierprops=dict(ms=2)); ax[0].set_yticks(range(1, len(order) + 1), [f"{NAME[FREE[j]]} ({rk[j]:.2f})" for j in order], fontsize=7); ax[0].invert_yaxis(); ax[0].set_xlabel("median ARI per held-out dataset", fontsize=8)
    x, y = A[:, FREE.index("plain")], A[:, 0]; ax[1].scatter(x, y, s=14, c=np.where(y > x + .01, "#1f4e9c", np.where(y < x - .01, "#d97706", "#9ca3af")), lw=0); ax[1].plot([0, 1], [0, 1], c="k", lw=.6); ax[1].set_xlabel("plain objective, ARI", fontsize=8); ax[1].set_ylabel("density-valley objective, ARI", fontsize=8); ax[1].set_aspect("equal")
    for a in ax: a.tick_params(labelsize=7)
    fig.tight_layout(); fig.savefig(FIG / "held.pdf"); plt.close(fig)
if __name__ == "__main__": sys.exit(main())
