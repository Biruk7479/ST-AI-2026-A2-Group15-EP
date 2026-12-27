"""Density-valley objective on a mutual-kNN Fermat graph. No labels, no N x N matrix.

f(S) = -MS(S) + Pen_rel(S) + alpha * Overlap(S) + beta * Split(S) + eps * |S| / kmax          (minimised)

  graph      Fermat weights d^p; an edge that is not mutual (only one end lists the other) costs `one_way` times more,
             so paths avoid the one-sided links that noise points create, while the graph stays as connected as before.
  M(i, j)    minimax distance: the largest mutual-reachability edge max(core_i, core_j, d_ij) on the best path. It is
             read off the minimum spanning forest, for the pool rows only: O(mN).
  Overlap    mean over medoids s of max_t max(core_s, core_t) / M(s, t): near 1 when no density valley separates s from t.
  Split      mean over points i of 1 - core_i / M(i, medoid of i): large when dense points reach their medoid only
             through a valley, i.e. when one cluster covers several density peaks.
  Pen_rel    undersized-cluster penalty with n_min = max(5, rel * N / k), relative to the average cluster size.
The constants were chosen on the 14 development sets with N <= 2,000 and then frozen (experiments/suite.py tests them).
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import breadth_first_order, connected_components, minimum_spanning_tree

from .fitness import FitnessConfig, FitnessTerms
from .graph import knn, zscore
from .pool import allowed_set, farthest_first_pool, pool_size

ALPHA, BETA, REL, ONE_WAY = 0.5, 0.25, 0.5, 4.0


def knn_nndescent(Z, K: int, seed: int = 0, n_jobs: int = -1):
    """Approximate K nearest neighbours (NN-Descent), self excluded."""
    from pynndescent import NNDescent
    N = Z.shape[0]
    ind, dist = NNDescent(Z.astype(np.float32), n_neighbors=K + 1, metric="euclidean", random_state=seed, n_jobs=n_jobs,
                          low_memory=True).neighbor_graph
    d = np.where(ind == np.arange(N)[:, None], np.inf, dist)
    o = np.argsort(d, axis=1, kind="stable")[:, :K]                      # drops self, or the farthest if self is absent
    return np.take_along_axis(d, o, 1).astype(np.float64), np.take_along_axis(ind, o, 1).astype(np.int64)


def mutual_graph(Z, K: int = 10, p: float = 2.0, one_way: float = ONE_WAY, backend: str = "exact"):
    """(G, H, rho, core): Fermat graph, mutual-reachability graph (both sparse), density, core distance."""
    N = Z.shape[0]
    d, idx = knn(Z, K) if backend == "exact" else knn_nndescent(Z, K)
    core = d[:, -1] + 1e-12
    r = np.repeat(np.arange(N), K); c = idx.ravel(); dd = d.ravel()
    A = sparse.csr_matrix((np.ones(N * K, np.float32), (r, c)), shape=(N, N))
    both = np.asarray((A.multiply(A.T))[r, c]).ravel() > 0
    w = np.maximum(dd ** p, 1e-12)
    w = np.where(both, w, one_way * w)
    G = sparse.csr_matrix((w, (r, c)), shape=(N, N)); G = G.maximum(G.T).tocsr()
    mr = np.maximum(dd, np.maximum(core[r], core[c]))
    H = sparse.csr_matrix((mr, (r, c)), shape=(N, N)); H = H.maximum(H.T).tocsr()
    return G, H, 1.0 / (d.mean(axis=1) + 1e-12), core


def minimax_rows(H, src: np.ndarray, dtype=np.float32) -> np.ndarray:
    """(m, N) float32 minimax distances from the points `src`, by one upward and one downward tree pass. O(mN)."""
    N, m = H.shape[0], len(src)
    F = minimum_spanning_tree(H)
    cap = 2.0 * float(F.data.max())
    F = (F + F.T).tocsr()
    M = np.full((N, m), np.inf, dtype=dtype)                        # node-major during the passes
    M[src, np.arange(m)] = 0.0
    n_c, lab = connected_components(F, directed=False)
    for root in np.unique(lab, return_index=True)[1]:
        order, pred = breadth_first_order(F, int(root), directed=False)
        par = pred[order[1:]]
        w = np.asarray(F[order[1:], par]).ravel().astype(dtype) if len(par) else np.empty(0, dtype)
        for v, u, e in zip(order[:0:-1].tolist(), par[::-1].tolist(), w[::-1].tolist()):       # leaves to root
            np.minimum(M[u], np.maximum(M[v], e), out=M[u])
        for v, u, e in zip(order[1:].tolist(), par.tolist(), w.tolist()):                      # root to leaves
            np.minimum(M[v], np.maximum(M[u], e), out=M[v])
    M[~np.isfinite(M)] = cap
    if dtype == np.float32:
        return np.ascontiguousarray(M.T)
    return M.T                                                           # large N: a view, no second copy


def two_nearest(T, S):
    """(own, a, b): row of the nearest medoid (lowest row on ties), smallest and second smallest distance per point."""
    if T.shape[1] < 1000:
        D = T[S]; P = np.partition(D, 1, axis=0)
        return D.argmin(axis=0), P[0], P[1]
    a = T[S[0]].copy(); b = np.full_like(a, np.inf); own = np.zeros(a.size, dtype=np.int64)
    for j in range(1, len(S)):                                           # row by row: no (k, N) copy, sequential reads
        r = T[S[j]]; lt = r < a
        np.minimum(b, np.maximum(r, a), out=b); own[lt] = j; np.minimum(a, r, out=a)
    return own, a, b


@dataclass(frozen=True)
class ValleyTable:
    M: np.ndarray            # (m, N) minimax distances, same rows as T
    C: np.ndarray            # (m,) pool, data indices
    core: np.ndarray         # (N,) float32 core distances
    alpha: float = ALPHA
    beta: float = BETA
    rel: float = REL         # > 0: n_min = max(5, rel * N / k); 0: the fixed n_min of the plain objective

    def terms(self, T, S, cfg: FitnessConfig) -> FitnessTerms:
        S = np.sort(np.asarray(S, dtype=np.int64)); k = S.size
        if k < 2:
            raise ValueError("fitness needs |S| >= 2")
        own, a, b = two_nearest(T, S)
        a = a.astype(np.float64); b = b.astype(np.float64)
        ms = float(np.divide(b - a, b, out=np.zeros_like(b), where=b > 0.0).mean())
        n = np.bincount(own, minlength=k); N = own.size
        n_min = max(5.0, self.rel * N / k) if self.rel > 0 else cfg.n_min
        pen = float(np.maximum(0.0, 1.0 - n / n_min).mean())
        f = -ms + cfg.lam * pen + cfg.eps * k / cfg.kmax
        if self.alpha or self.beta:
            f += self.alpha * self.overlap(S) + self.beta * self.split(S, own)
        return FitnessTerms(float(f), ms, pen, n)

    def overlap(self, S) -> float:
        cs = self.core[self.C[S]]
        R = np.maximum(cs[:, None], cs[None]) / np.maximum(self.M[np.ix_(S, self.C[S])].astype(np.float64), 1e-12)
        np.fill_diagonal(R, 0.0)
        return float(np.minimum(R, 1.0).max(axis=1).mean())

    def split(self, S, own) -> float:
        return float((1.0 - self.core / np.maximum(self.M[S[own], np.arange(own.size)], self.core)).mean())


@dataclass(frozen=True)
class ValleyProblem:
    C: np.ndarray; T: np.ndarray; rho: np.ndarray; core: np.ndarray; cfg: FitnessConfig; Z: np.ndarray; timings: dict


def precompute_valley(X, K: int = 10, p: float = 2.0, drop_pct: float = 15.0, alpha: float = ALPHA, beta: float = BETA,
                      rel: float = REL, one_way: float = ONE_WAY, backend: str = "exact") -> ValleyProblem:
    t0 = time.perf_counter(); Z = zscore(X) if X.dtype != np.float32 else X; N = Z.shape[0]     # float32 input: already z-scored
    G, H, rho, core = mutual_graph(Z, K, p, one_way, backend); t1 = time.perf_counter()
    C, T, _ = farthest_first_pool(G, rho, allowed_set(rho, drop_pct), pool_size(N)); t2 = time.perf_counter()
    M = minimax_rows(H, C, np.float32 if N <= 200_000 else np.float16); t3 = time.perf_counter()
    cfg = replace(FitnessConfig.from_N(N), valley=ValleyTable(M, C, core.astype(np.float32), alpha, beta, rel))
    return ValleyProblem(C, T, rho, core, cfg, Z, {"graph": t1 - t0, "pool": t2 - t1, "minimax": t3 - t2})
