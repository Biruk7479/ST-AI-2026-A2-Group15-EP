#!/usr/bin/env python
"""Empirical check of the pool distortion bound (paper Section 3.8, Proposition 2).

For every dataset with N <= 2000 (all-points geodesic matrix fits in memory) and k = the true number of clusters:
  * M_all : near-optimal k-medoids on ALL points in the geodesic metric (FasterPAM, 30 restarts, best of them);
  * Cost_all = sum_x d(x, M_all);
  * c(m)  : the nearest pool point of each medoid m in M_all, M_C = {c(m)};
  * B     = sum_m n_m d(m, c(m))   (n_m = size of m's cluster)   -- the additive term of the bound;
  * Cost(M_C) <= Cost_all + B      (checked on every dataset, it is a theorem);
  * Cost_C^best : best cost found by a restricted search (medoids in the pool only), an upper bound on Cost(C*).
epsilon_bound = B / Cost_all, epsilon_swap = Cost(M_C)/Cost_all - 1, epsilon_best = Cost_C^best/Cost_all - 1.
Writes paper/tables/pool_distortion.tex and results/tables/pool_distortion.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "experiments"))

import kmedoids                                           # noqa: E402
from dmep import data                                     # noqa: E402
from dmep.pool import precompute                          # noqa: E402
from gate import DEFAULT_YAML, load_defaults              # noqa: E402
from paper_results import PRETTY, TAB, write_tex          # noqa: E402


def cost_of(Dm, medoids):
    return float(Dm[medoids].min(axis=0).sum())


def restricted_search(Dc, k, rng, restarts=60, iters=40):
    """Voronoi-iteration k-medoids with medoids restricted to the rows of Dc (m, N). Best of `restarts`."""
    m, N = Dc.shape
    best = np.inf
    for _ in range(restarts):
        S = [int(rng.integers(m))]
        dmin = Dc[S[0]].copy()
        for _ in range(k - 1):                                   # k-means++ style seeding from the candidates
            gain = np.minimum(Dc, dmin).sum(axis=1)
            probs = np.maximum(dmin.sum() - gain, 0) + 1e-12
            probs[S] = 0
            S.append(int(rng.choice(m, p=probs / probs.sum())))
            dmin = np.minimum(dmin, Dc[S[-1]])
        S = np.array(S)
        for _ in range(iters):
            lab = Dc[S].argmin(axis=0)
            new = S.copy()
            for j in range(k):
                mem = np.flatnonzero(lab == j)
                if mem.size:
                    new[j] = int(Dc[:, mem].sum(axis=1).argmin())
            if np.array_equal(new, S):
                break
            S = new
        best = min(best, float(Dc[S].min(axis=0).sum()))
    return best


def main():
    defaults, _ = load_defaults(str(DEFAULT_YAML))
    g, pl = defaults["graph"], defaults["pool"]
    rng = np.random.default_rng(0)
    rows, out = [], {}
    for name in data.names():
        ds = data.load(name)
        if ds.n > 2000:
            continue
        pre = precompute(ds.X, K=int(g["K"]), p=float(g["p"]), drop_pct=float(pl["drop_pct"]))
        D = dijkstra(pre.G, directed=False)
        fin = np.isfinite(D)
        Lam = 2.0 * D[fin].max()
        D[~fin] = Lam
        D = D.astype(np.float64)
        k = int(ds.k_true)
        N = ds.n
        best = None
        for s in range(30):
            r = kmedoids.fasterpam(D.astype(np.float32), k, max_iter=100, init="random", random_state=s)
            if best is None or r.loss < best.loss:
                best = r
        M = np.array(best.medoids)
        cost_all = cost_of(D, M)
        lab = D[M].argmin(axis=0)
        n_m = np.bincount(lab, minlength=k)
        C = pre.C
        c_of_m = np.array([C[int(np.argmin(D[m, C]))] for m in M])
        d_mc = np.array([D[m, c] for m, c in zip(M, c_of_m)])
        B = float((n_m * d_mc).sum())
        cost_MC = cost_of(D, c_of_m)
        assert cost_MC <= cost_all + B + 1e-6 * cost_all, "bound violated"
        cost_best = min(cost_MC, restricted_search(D[C], k, rng))
        R_cov = float(D[C].min(axis=0).max())
        out[name] = {"N": N, "k": k, "m": int(len(C)), "cost_all": cost_all, "B": B, "cost_MC": cost_MC,
                     "cost_best": cost_best, "r_med": float(d_mc.max()), "R_cov": R_cov, "mu": cost_all / N,
                     "eps_bound": B / cost_all, "eps_swap": cost_MC / cost_all - 1, "eps_best": cost_best / cost_all - 1,
                     "bound_holds": True}
        o = out[name]
        rows.append(f"{PRETTY[name]} & {N} & {k} & {o['m']} & {o['mu']:.3g} & {o['r_med']:.2g} & {o['R_cov']:.2g} & "
                    f"{100 * o['eps_bound']:.2f} & {100 * o['eps_swap']:.2f} & {100 * o['eps_best']:.2f} \\\\")
        print(name, {k_: (round(v, 4) if isinstance(v, float) else v) for k_, v in o.items()}, flush=True)
    L = [r"\begin{table*}[t]",
         r"\caption{Empirical check of Proposition~\ref{prop:coreset} (true $k$, geodesic metric). $m$: pool size; "
         r"$\bar d$: mean geodesic distance of a point to its nearest medoid in the all-points solution; $r_{\rm med}$: largest "
         r"distance from a medoid of that solution to its nearest pool point; $R_{\rm cov}$: covering radius of the pool "
         r"over all points. $\varepsilon_B=B/{\rm Cost}(M_{\rm all})$ is the bound, $\varepsilon_{\rm swap}$ the excess of "
         r"the solution obtained by moving every medoid to its nearest pool point, $\varepsilon_{\rm best}$ the excess of the "
         r"best pool-restricted solution found (all in \%). The bound held on every dataset. Pendigits is omitted "
         r"($N>2000$, no all-points matrix).}\label{tab:pooldist}",
         r"\centering\scriptsize", r"\setlength{\tabcolsep}{3pt}", r"\fitbox{\begin{tabular}{@{}lrrrrrrrrr@{}}", r"\toprule",
         r"Dataset & $N$ & $k$ & $m$ & $\bar d$ & $r_{\rm med}$ & $R_{\rm cov}$ & $\varepsilon_B$ & $\varepsilon_{\rm swap}$ & "
         r"$\varepsilon_{\rm best}$ \\", r"\midrule", *rows, r"\botrule", r"\end{tabular}}", r"\end{table*}"]
    write_tex(TAB / "pool_distortion.tex", L)
    (ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "tables" / "pool_distortion.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
