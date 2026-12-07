"""Slow, obviously-correct reference implementations used only by tests (dense N x N is fine at N<=100)."""
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import floyd_warshall


def ref_graph(Z, K, p):
    """Brute-force kNN graph. Returns (W dense symmetric weights, knn_dist (N,K))."""
    N = len(Z)
    D = np.sqrt(((Z[:, None, :] - Z[None, :, :]) ** 2).sum(-1))
    W = np.zeros((N, N))
    nbr = np.empty((N, K), dtype=int)
    for i in range(N):
        order = np.argsort(D[i], kind="stable")
        order = order[order != i][:K]
        nbr[i] = order
        for j in order:
            w = D[i, j] ** p
            w = w if w > 0 else 1e-12
            W[i, j] = W[j, i] = w
    return W, np.take_along_axis(D, nbr, axis=1)


def ref_geodesic(W):
    """All-pairs shortest paths by Floyd-Warshall (independent of Dijkstra)."""
    return floyd_warshall(sparse.csr_matrix(W), directed=False)


def ref_pool(Dg, rho, m, drop_pct=15.0):
    """Slow farthest-first, written straight from DESIGN.md 4.3 (plus clarification C2)."""
    thr = np.percentile(rho, drop_pct)
    A = np.flatnonzero(rho >= thr)
    m_eff = min(m, len(A))
    C = [int(A[np.argmax(rho[A])])]
    dmin = Dg[C[0]].copy()
    while len(C) < m_eff:
        cand = np.array([i for i in A if i not in C])
        unr = cand[np.isinf(dmin[cand])]
        c = int(unr[np.argmax(rho[unr])]) if len(unr) else int(cand[np.argmax(dmin[cand])])
        C.append(c)
        dmin = np.minimum(dmin, Dg[c])
    return np.array(C)


def toy_table():
    """The 4 x 6 geodesic table of DESIGN.md section 8 (Lambda = 10), as float32 like the real T."""
    L = 10.0
    return np.array([[0, 1, 2, L, L, L],
                     [1, 0, 1, L, L, L],
                     [L, L, L, 0, 1, 2],
                     [L, L, L, 1, 0, 1]], dtype=np.float32)


def ref_fitness(T, S, n_min, kmax, lam=1.0, eps=1e-3):
    """Per-point Python loop straight from DESIGN.md 4.6. Returns (f, ms, pen, n)."""
    S = sorted(int(s) for s in S)
    k, N = len(S), T.shape[1]
    sil, n = [], [0] * k
    for i in range(N):
        col = [float(T[s, i]) for s in S]
        order = sorted(range(k), key=lambda r: (col[r], r))     # ties -> lowest row index
        a, b = col[order[0]], col[order[1]]
        mx = max(a, b)
        sil.append(0.0 if mx == 0 else (b - a) / mx)
        n[order[0]] += 1
    ms = sum(sil) / N
    pen = sum(max(0.0, 1.0 - nj / n_min) for nj in n) / k
    return -ms + lam * pen + eps * k / kmax, ms, pen, n