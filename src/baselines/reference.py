"""Reference clustering baselines added for the paper. Label-free inputs only (z-scored Z and, for true-k modes,
k as an integer); labels are used by the runner after the run.

  fasterpam_true_k  FasterPAM (Schubert & Rousseeuw 2021, `kmedoids` package), Euclidean, random initial medoids.
                    The exact swap-based k-medoids of Paradigm A. Needs the N x N distance matrix (float32).
  dpc_true_k        Density Peak Clustering (Rodriguez & Laio 2014), Gaussian kernel, d_c = 2% quantile of the
                    pairwise distances (fixed 2,000-point subsample), the k largest gamma = rho * delta as centres.
                    Root of Paradigm B. Deterministic; O(N^2) time, O(N * chunk) memory.
  spectral_true_k   Spectral clustering on the symmetric 10-NN graph (scikit-learn, cluster_qr assignment):
                    the standard non-convex reference.
  hdbscan           HDBSCAN (scikit-learn) with one global rule min_cluster_size = max(5, floor(N / 100)), the same
                    n_min as our fitness; label-free (k is found). Noise becomes one extra group, as for DBSCAN.
"""
from __future__ import annotations

import time

import numpy as np

from .common import MethodResult

KNN_SPECTRAL = 10
DPC_PCT = 0.02


def _sq_block(Z, s, e, sq):
    return np.maximum(sq[s:e, None] + sq[None, :] - 2.0 * Z[s:e] @ Z.T, 0.0)


def pairwise_float32(Z: np.ndarray, chunk: int = 1024) -> np.ndarray:
    """Euclidean N x N distance matrix in float32, built in row blocks."""
    n = Z.shape[0]
    D = np.empty((n, n), dtype=np.float32)
    sq = (Z * Z).sum(axis=1)
    for s in range(0, n, chunk):
        e = min(n, s + chunk)
        D[s:e] = np.sqrt(_sq_block(Z, s, e, sq))
    np.fill_diagonal(D, 0.0)
    return D


def run_fasterpam_true_k(Z: np.ndarray, k_true: int, seed: int) -> MethodResult:
    import kmedoids
    t0 = time.perf_counter()
    D = pairwise_float32(Z)
    r = kmedoids.fasterpam(D, int(k_true), init="random", random_state=int(seed), n_cpu=1)
    del D
    med = np.asarray(r.medoids, dtype=np.int64)
    return MethodResult("fasterpam_true_k", np.asarray(r.labels, dtype=np.int64), int(k_true),
                        time.perf_counter() - t0, medoids=med,
                        config={"k": int(k_true), "init": "random", "seed": int(seed)},
                        extra={"loss": float(r.loss)})


def run_dpc_true_k(Z: np.ndarray, k_true: int, chunk: int = 512) -> MethodResult:
    t0 = time.perf_counter()
    n, k = Z.shape[0], int(k_true)
    sq = (Z * Z).sum(axis=1)
    sub = np.random.default_rng(0).choice(n, min(n, 2000), replace=False)
    Zs = Z[sub]
    Ds = np.sqrt(_sq_block(Zs, 0, len(sub), (Zs * Zs).sum(axis=1)))
    dc = float(np.quantile(Ds[np.triu_indices(len(sub), 1)], DPC_PCT))
    dc = max(dc, 1e-12)
    rho = np.empty(n)
    for s in range(0, n, chunk):
        e = min(n, s + chunk)
        rho[s:e] = np.exp(-_sq_block(Z, s, e, sq) / dc ** 2).sum(axis=1) - 1.0
    order = np.argsort(-rho, kind="stable")
    rank = np.empty(n, dtype=np.int64)
    rank[order] = np.arange(n)
    delta = np.empty(n)
    nh = np.full(n, -1, dtype=np.int64)
    for s in range(0, n, chunk):
        e = min(n, s + chunk)
        D = np.where(rank[None, :] < rank[s:e, None], _sq_block(Z, s, e, sq), np.inf)
        nh[s:e] = D.argmin(axis=1)
        delta[s:e] = np.sqrt(D[np.arange(e - s), nh[s:e]])
    top = int(order[0])
    delta[top] = float(np.sqrt(_sq_block(Z, top, top + 1, sq).max()))
    nh[top] = -1
    centres = [int(c) for c in np.argsort(-(rho * delta), kind="stable")[:k]]
    if top not in centres:                       # the densest point always leads a cluster
        centres[-1] = top
    lab = np.full(n, -1, dtype=np.int64)
    lab[centres] = np.arange(k)
    for i in order:
        if lab[i] < 0:
            lab[i] = lab[nh[i]]
    return MethodResult("dpc_true_k", lab, k, time.perf_counter() - t0, medoids=np.array(centres, dtype=np.int64),
                        config={"k": k, "pct": DPC_PCT, "deterministic": True}, extra={"dc": dc})


def run_spectral_true_k(Z: np.ndarray, k_true: int, seed: int) -> MethodResult:
    import warnings
    from sklearn.cluster import SpectralClustering
    t0 = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")              # "graph is not fully connected" on some sets is expected
        lab = SpectralClustering(n_clusters=int(k_true), affinity="nearest_neighbors", n_neighbors=KNN_SPECTRAL,
                                 assign_labels="cluster_qr", random_state=int(seed)).fit_predict(Z)
    return MethodResult("spectral_true_k", lab.astype(np.int64), int(k_true), time.perf_counter() - t0,
                        config={"k": int(k_true), "n_neighbors": KNN_SPECTRAL, "seed": int(seed)})


def run_hdbscan(Z: np.ndarray) -> MethodResult:
    from sklearn.cluster import HDBSCAN
    t0 = time.perf_counter()
    mcs = max(5, Z.shape[0] // 100)
    raw = HDBSCAN(min_cluster_size=mcs, copy=True).fit_predict(Z)
    k = int(raw.max()) + 1 if raw.max() >= 0 else 0
    lab = np.where(raw < 0, k, raw).astype(np.int64)
    n_noise = int((raw < 0).sum())
    return MethodResult("hdbscan", lab, k, time.perf_counter() - t0,
                        config={"min_cluster_size": int(mcs), "deterministic": True},
                        extra={"n_noise": n_noise, "noise_fraction": n_noise / Z.shape[0]})
