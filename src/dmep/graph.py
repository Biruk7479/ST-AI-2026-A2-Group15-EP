"""Preprocessing and kNN graph (DESIGN.md 4.2).

Pure functions, no labels anywhere. Everything here is deterministic.
"""
from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from sklearn.neighbors import NearestNeighbors

EDGE_FLOOR = 1e-12  # scipy csgraph treats an explicit 0 as "no edge" (4.2 step 4)


def zscore(X) -> np.ndarray:
    """Z-score every feature (population std, ddof=0). Constant features become 0."""
    X = np.asarray(X, dtype=np.float64)
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd = np.where(sd > 0.0, sd, 1.0)  # clarification C6: constant column -> all zeros, no NaN
    return (X - mu) / sd


def knn(Z: np.ndarray, K: int) -> tuple[np.ndarray, np.ndarray]:
    """Exact K nearest neighbours of every point, the point itself excluded.

    Returns (dist, idx), both (N, K), sorted by increasing distance.
    kneighbors() with no argument is sklearn's "exclude the query point" mode; it
    removes the point by index, so it stays correct when there are more than K duplicates.
    """
    N = Z.shape[0]
    if not 1 <= K < N:
        raise ValueError(f"need 1 <= K < N, got K={K}, N={N}")
    nn = NearestNeighbors(n_neighbors=K).fit(Z)
    dist, idx = nn.kneighbors()
    if (idx == np.arange(N)[:, None]).any():  # defensive: never silently keep a self-loop
        raise RuntimeError("kNN returned a self-match")
    return dist, idx


def build_graph(Z: np.ndarray, K: int = 10, p: float = 2.0):
    """Symmetrised kNN graph with Fermat weights w_ij = ||z_i - z_j||^p, plus density.

    Returns (G, rho): G is an (N, N) *sparse* CSR matrix with at most 2*N*K entries,
    rho_i = 1 / (mean Euclidean distance to the K neighbours + 1e-12).
    """
    N = Z.shape[0]
    dist, idx = knn(Z, K)
    w = dist ** p
    w = np.where(w == 0.0, EDGE_FLOOR, w)               # duplicates: weight 0 -> 1e-12
    rows = np.repeat(np.arange(N), K)
    A = sparse.csr_matrix((w.ravel(), (rows, idx.ravel())), shape=(N, N))
    G = A.maximum(A.T).tocsr()                           # union; weights are symmetric so max == the weight
    rho = 1.0 / (dist.mean(axis=1) + 1e-12)
    return G, rho


def components(G) -> tuple[int, np.ndarray]:
    """Number of connected components of G and the component label of every point."""
    n, lab = connected_components(G, directed=False)
    return int(n), lab