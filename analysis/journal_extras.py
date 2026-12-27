"""Worked example, failure analysis and ablation by k for the journal version. python analysis/journal_extras.py --bench DIR
Uses the frozen objective and stored suite results; nothing is tuned here."""
import argparse, json, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "analysis"), str(ROOT / "experiments")]
import journal_results as J, suite
from sklearn.metrics import adjusted_rand_score
from dmep import ep
from dmep.fitness import FitnessConfig, assign, fitness_terms
from dmep.valley import precompute_valley
R, med, khit = J.R, J.med, J.khit
def terms(P, S):
    S = np.sort(S); t = fitness_terms(P.T, S, P.cfg); v = P.cfg.valley; own = assign(P.T, S)[1]; N = own.size
    p0 = fitness_terms(P.T, S, FitnessConfig.from_N(N))
    return dict(k=len(S), sizes=t.n.tolist(), ms=t.ms, pen=t.pen, ov=v.overlap(S), sp=v.split(S, own), f=t.f, pen0=p0.pen, f0=p0.f)
def best(P, cfg, k=0, seeds=range(10)): return min((ep.run_ep(P.T, P.C, P.rho[P.C], cfg, ep.EPConfig(k_fixed=k), s) for s in seeds), key=lambda e: e.f).S
def ref_medoids(P, y):
    """One medoid per reference class: the pool point of that class with the smallest geodesic distance sum to it (None if a class has none)."""
    S = [(np.where(y[P.C] == c, P.T[:, y == c].sum(1), np.inf)) for c in range(1, y.max() + 1)]
    return None if any(not np.isfinite(v).any() for v in S) else np.array([int(np.argmin(v)) for v in S])
def ref_f(n):
    """Lowest f of the reference medoids over the references of dataset n."""
    X, refs = suite.load(n); P = precompute_valley(X); f = [np.inf]
    for y in refs:
        S = ref_medoids(P, y) if 2 <= y.max() <= P.cfg.kmax else None
        if S is not None: f.append(fitness_terms(P.T, S, P.cfg).f)
    return n, float(min(f))
def named(n):
    X, refs = suite.load(n); P = precompute_valley(X); k = int(refs[0].max()); F = {}; keep = {}
    A = R[n]["m"]["dmep"]["ari"]; typ = int(np.argmin(np.abs(np.array(A) - np.median(A))))
    for lab, S in (("free", best(P, P.cfg)), ("typical", best(P, P.cfg, 0, [typ])), ("true", best(P, P.cfg, k)), ("reference", ref_medoids(P, refs[0])), ("plain", best(P, FitnessConfig.from_N(len(X))))):
        if S is None: continue
        l = assign(P.T, S)[1]; F[lab] = dict(terms(P, S), ari=float(adjusted_rand_score(refs[0], l))); keep[lab] = (X, refs[0], l, P.C[np.sort(S)])
    return n, F, keep
PRET = {"iris": "Iris", "wine": "Wine", "seeds": "Seeds", "pendigits": "Pendigits", "circles_noisy": "Circles-noisy", "sipu/s2": "s2"}
def row(t): return f"{t['k']} & {-t['ms']:.3f} & {t['pen']:.3f} & {.5 * t['ov']:.3f} & {.25 * t['sp']:.3f} & {t['f']:.3f}"
def write_tables(out):
    """LaTeX tables from the json record; also adds the lowest-f-of-ten summary, which needs only stored results."""
    H = sorted(n for n in R if "/" in n); low = lambda n, m: R[n]["m"][m]["ari"][int(np.argmin(R[n]["m"][m]["f"]))]
    out["lowest_f_run"] = {m: round(float(np.mean([low(n, m) for n in H])), 3) for m in ("dmep", "plain")}
    def tab(path, cap, lab, spec, head, L): (J.TAB / path).write_text("\n".join([r"\begin{table}[!htbp]", rf"\caption{{{cap}}}\label{{{lab}}}", r"\centering\footnotesize\setlength{\tabcolsep}{4pt}", rf"\begin{{tabular}}{{@{{}}{spec}@{{}}}}", r"\toprule", head + r" \\", r"\midrule", *L, r"\botrule", r"\end{tabular}", r"\end{table}"]) + "\n")
    parts = r"$k$ & $-\mathrm{MS}$ & size & $\alpha\,$Overlap & $\beta\,$Split & $f$"; S = out["named"]["spirals"]
    tab("example.tex", r"The two partitions of Fig.~\ref{fig:example}, term by term. Both are scored on the same tables. The term $10^{-3}k/k_{\max}$ is below 0.001 and not shown.", "tab:example", "lrrrrrrrr", "Partition & " + parts + " & $f_0$ & ARI", [f"{nm} & {row(S[l])} & {S[l]['f0']:.3f} & {S[l]['ari']:.3f} " + r"\\" for l, nm in (("plain", "(b) chosen by $f_0$"), ("free", "(c) chosen by $f$"))])
    L = []
    for n, nm in PRET.items():
        F = out["named"][n]
        for l, w in ([("typical", "typical run")] if n == "sipu/s2" else []) + [("free", "best run"), ("true", "best run, $k$ given"), ("reference", "reference medoids")]: L.append(f"{nm} & {w} & {row(F[l])} & {F[l]['ari']:.3f} " + r"\\"); nm = ""
        L.append(r"\addlinespace")
    tab("failures.tex", r"Failures of the density-valley objective, term by term. Best run: lowest $f$ of ten. Reference medoids: one medoid per reference class, the candidate of that class with the smallest geodesic distance sum to it. A lower $f$ is what the search looks for.", "tab:failures", "llrrrrrrr", "Dataset & Partition & " + parts + " & ARI", L[:-1])
    g = list(out["abl"]["dmep"]); L = [f"{J.NAME[m]} & " + " & ".join(f"{out['abl'][m][q][0]:.3f} & {out['abl'][m][q][1]}" for q in g) + r" \\" for m in J.ABL]
    tab("abl_k.tex", r"Ablation by the number of reference clusters (the smallest, if a dataset has several references): mean ARI, and (found) the number of datasets where $k$ is found. The split was made after seeing the results.", "tab:abl_k", "lrrrrrr", " & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{{q.replace('-', '--').replace('10+', '10 or more')} clusters ({out['abl']['dmep'][q][2]} sets)}}" for q in g) + r" \\" + "\nVariant & " + " & ".join(["ARI & found"] * 3), L)
def main():
    a = argparse.ArgumentParser(); a.add_argument("--bench", required=True); a.add_argument("--tables-only", action="store_true"); a = a.parse_args(); suite.BENCH = a.bench; rec = ROOT / "results/tables/journal_extras.json"
    if a.tables_only: out = json.loads(rec.read_text()); write_tables(out); rec.write_text(json.dumps(out, indent=1)); return
    out = {}
    H = sorted(n for n in R if "/" in n)
    # 1. ablation by number of clusters
    G = {"2-3": [n for n in H if min(R[n]["k"]) <= 3], "4-9": [n for n in H if 4 <= min(R[n]["k"]) <= 9], "10+": [n for n in H if min(R[n]["k"]) >= 10]}
    out["abl"] = {m: {g: [round(float(np.mean([med(n, m) for n in S])), 3), sum(khit(n, m) for n in S), len(S)] for g, S in G.items()} for m in J.ABL}
    # 2. wrong k: is a partition with a reference k worse on f? Candidates: 10 told-k runs and the medoids of the reference classes
    wrong = {"held": [n for n in H if not khit(n, "dmep")], "dev": [n for n in J.DEV if not khit(n, "dmep")]}
    with Pool(5) as p:
        N = p.map_async(named, ["pendigits", "sipu/s2", "spirals", "iris", "wine", "seeds", "circles_noisy"], 1); rf = dict(p.map(ref_f, wrong["held"] + wrong["dev"], 1)); N = N.get()
    for tag, W in wrong.items():
        T = [n for n in W if "dmep_true_k" in R[n]["m"]]; fk = {n: min(rf[n], min(R[n]["m"]["dmep_true_k"]["f"])) for n in T}
        out["wrong_" + tag] = dict(wrong=len(W), testable=len(T), best_run_beats_k=sum(min(R[n]["m"]["dmep"]["f"]) < fk[n] - 1e-6 for n in T), median_run_beats_k=sum(med(n, "dmep", "f") < fk[n] - 1e-6 for n in T),
            search_miss=[(n, round(min(R[n]["m"]["dmep"]["f"]), 3), round(fk[n], 3)) for n in T if min(R[n]["m"]["dmep"]["f"]) >= fk[n] - 1e-6], typical_miss=[n for n in T if med(n, "dmep", "f") >= fk[n] - 1e-6])
    # 3. term by term on named datasets
    out["named"] = {n: F for n, F, _ in N}; keep = {(n, l): v for n, _, K in N for l, v in K.items()}
    write_tables(out); rec.write_text(json.dumps(out, indent=1))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    col = plt.get_cmap("tab20").colors
    def sc(ax, X, l, m, ti):
        ax.scatter(X[:, 0], X[:, 1], c=[col[(2 * v) % 20 + (v >= 10)] for v in l], s=3, lw=0, rasterized=True)
        if m is not None: ax.plot(X[m, 0], X[m, 1], "k*", ms=8, mec="w", mew=.5)
        ax.set_title(ti, fontsize=8); ax.set_xticks([]); ax.set_yticks([])
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.5))
    for i, (l, ti) in enumerate((("reference", "reference"), ("plain", "chosen by $f_0$"), ("free", "chosen by $f$"))):
        X, y, lb, m = keep["spirals", l]; sc(ax[i], X, y - 1 if i == 0 else lb, None if i == 0 else m, f"({'abc'[i]}) {ti}, $k={2 if i == 0 else len(m)}$"); ax[i].set_aspect("equal")
    fig.tight_layout(); fig.savefig(J.FIG / "example.pdf", dpi=250); plt.close(fig)
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.0))
    for i, (n, nm) in enumerate((("circles_noisy", "Circles-noisy"), ("sipu/s2", "s2"))):
        X, y, l, m = keep[n, "typical"]; sc(ax[2 * i], X, y - 1, None, f"{nm}: reference"); sc(ax[2 * i + 1], X, l, m, f"{nm}: DM-EP, $k={len(m)}$")
    fig.tight_layout(); fig.savefig(J.FIG / "failures.pdf", dpi=250)
if __name__ == "__main__": main()
