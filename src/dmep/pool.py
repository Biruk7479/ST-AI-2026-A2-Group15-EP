"""Candidate pool and geodesic table (DESIGN.md 4.3, 4.4, Algorithm 1). No labels, no RNG."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import dijkstra

from .graph import build_graph, zscore


def pool_size(N: int) -> int:
    """m = min(N, max(100, ceil(4 sqrt N)), 512)."""
    return int(min(N, max(100, math.ceil(4.0 * math.sqrt(N))), 512))


def allowed_set(rho: np.ndarray, drop_pct: float = 15.0) -> np.ndarray:
    """Indices with rho >= the drop_pct-th percentile of rho (drops the bottom ~15%)."""
    thr = np.percentile(rho, drop_pct)
    return np.flatnonzero(rho >= thr)


def farthest_first_pool(G, rho: np.ndarray, allowed: np.ndarray, m: int):
    """Farthest-first traversal in graph distance, restricted to `allowed`.

    Returns (C, T, Lam): pool data indices (m_eff,), table T (m_eff, N) float32 C-order,
    and the cap Lam = 2 * max finite entry. m_eff = min(m, len(allowed)); already chosen
    points are never picked again (clarification C2).
    """
    N = G.shape[0]
    m_eff = int(min(m, len(allowed)))
    if m_eff < 1:
        raise ValueError("empty allowed set")
    in_A = np.zeros(N, dtype=bool)
    in_A[allowed] = True
    chosen = np.zeros(N, dtype=bool)
    C = np.empty(m_eff, dtype=np.int64)
    T = np.empty((m_eff, N), dtype=np.float32)
    dmin = np.full(N, np.inf)                 # float64, so pool choice never depends on float32 rounding
    max_finite = 0.0
    for j in range(m_eff):
        if j == 0:
            c = int(allowed[np.argmax(rho[allowed])])
        else:
            cand = in_A & ~chosen
            unreached = np.flatnonzero(cand & np.isinf(dmin))
            if unreached.size:                # a component with no pool point yet: densest allowed point in it
                c = int(unreached[np.argmax(rho[unreached])])
            else:                             # classic farthest-first
                idx = np.flatnonzero(cand)
                c = int(idx[np.argmax(dmin[idx])])
        chosen[c] = True
        C[j] = c
        row = dijkstra(G, directed=False, indices=c)      # one source at a time: float64 (N,)
        np.minimum(dmin, row, out=dmin)
        fin = np.isfinite(row)
        if fin.any():
            max_finite = max(max_finite, float(row[fin].max()))
        T[j] = row                            # inf stays inf in float32 for now
    Lam = 2.0 * max_finite
    T[~np.isfinite(T)] = Lam                  # unreachable pairs -> Lambda
    return C, T, Lam


@dataclass(frozen=True)
class Precomputed:
    C: np.ndarray          # (m,) pool, as data indices
    T: np.ndarray          # (m, N) float32, T[j, i] = D_G(C[j], i), unreachable = Lam
    Lam: float
    rho: np.ndarray
    allowed: np.ndarray
    Z: np.ndarray
    G: sparse.csr_matrix
    K: int
    p: float
    timings: dict


def precompute(X, K: int = 10, p: float = 2.0, m: int | None = None, drop_pct: float = 15.0) -> Precomputed:
    """Algorithm 1: Z-score, kNN graph, density, allowed set, pool, geodesic table."""
    t0 = time.perf_counter()
    Z = zscore(X)
    t1 = time.perf_counter()
    G, rho = build_graph(Z, K, p)
    t2 = time.perf_counter()
    N = Z.shape[0]
    m_req = pool_size(N) if m is None else int(m)
    allowed = allowed_set(rho, drop_pct)
    C, T, Lam = farthest_first_pool(G, rho, allowed, m_req)
    t3 = time.perf_counter()
    timings = {"zscore": t1 - t0, "knn_graph": t2 - t1, "pool_dijkstra": t3 - t2}
    return Precomputed(C=C, T=T, Lam=Lam, rho=rho, allowed=allowed, Z=Z, G=G, K=K, p=p, timings=timings)