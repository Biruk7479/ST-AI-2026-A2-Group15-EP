"""K-Means++ baselines (DESIGN.md section 9, C10). sklearn KMeans(init="k-means++", n_init=10), Euclidean on Z.

(i)  true k:      k is GIVEN by the caller (an integer, not the labels).
(ii) selected k:  k in [2, kmax] with the best Euclidean silhouette on Z (ties go to the smaller k, as in gate G1).
The seed is KMeans' random_state, so one seed = one reproducible run. Representatives are centroids, not data points.
"""
from __future__ import annotations

import time

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from .common import MethodResult

N_INIT = 10


def _fit(Z: np.ndarray, k: int, seed: int) -> np.ndarray:
    return KMeans(n_clusters=int(k), init="k-means++", n_init=N_INIT, random_state=int(seed)).fit_predict(Z)


def run_kmeanspp_true_k(Z: np.ndarray, k_true: int, seed: int):
    """K-Means++ with the true number of clusters. O(n_init * iterations * N k d)."""
    t0 = time.perf_counter()
    lab = _fit(Z, k_true, seed)
    return MethodResult("kmeanspp_true_k", lab.astype(np.int64), int(k_true), time.perf_counter() - t0,
                        config={"k": int(k_true), "n_init": N_INIT, "seed": int(seed)})


def run_kmeanspp_ksel(Z: np.ndarray, kmax: int, seed: int, kmin: int = 2):
    """K-Means++ for every k in [kmin, kmax], keep the best silhouette (C10: same range SDPS searches).

    Cost: (kmax - kmin + 1) fits plus as many silhouette scores; silhouette_score is O(N^2 d) per k, so this
    baseline is quadratic in N. That is a property of the method, report it, do not hide it.
    """
    t0 = time.perf_counter()
    labs, sil = {}, {}
    for k in range(int(kmin), int(kmax) + 1):
        labs[k] = _fit(Z, k, seed)
        sil[k] = float(silhouette_score(Z, labs[k]))
    k_sel = max(sil, key=lambda k: (sil[k], -k))
    return MethodResult("kmeanspp_ksel", labs[k_sel].astype(np.int64), int(k_sel), time.perf_counter() - t0,
                        config={"kmin": int(kmin), "kmax": int(kmax), "n_init": N_INIT, "seed": int(seed)},
                        extra={"silhouette_by_k": sil})