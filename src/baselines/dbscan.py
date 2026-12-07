"""DBSCAN baseline (DESIGN.md section 9, optional; Task 4b). Label-free, deterministic, no seed, no yaml.

One global rule for every dataset, nothing tuned per dataset:
  min_samples = max(4, 2 d)                      (the usual rule of thumb, d = number of features)
  eps         = knee of the sorted k-distance curve, k = min_samples - 1 other points (sklearn counts the point itself)
The knee is the point of the sorted curve farthest below the straight line joining its first and last points
(both axes scaled to [0, 1]). Runs on the z-scored data Z, never on labels.

Noise points (sklearn label -1) get their own extra group id = number of clusters, so ARI and NMI treat noise as one
group; `k` counts clusters WITHOUT noise, and extra["noise_fraction"] is logged.
"""
from __future__ import annotations

import time

import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.neighbors import NearestNeighbors

from .common import MethodResult


def min_samples_of(d: int) -> int:
    """max(4, 2 d)."""
    return max(4, 2 * int(d))


def knee_eps(Z: np.ndarray, min_samples: int) -> float:
    """eps from the sorted (min_samples-1)-th neighbour distance curve. Exact kNN, O(N^2 d) worst case."""
    N = Z.shape[0]
    kk = min(min_samples - 1, N - 1)
    dist, _ = NearestNeighbors(n_neighbors=kk).fit(Z).kneighbors()
    y = np.sort(dist[:, -1])
    if y[-1] <= y[0]:                                   # flat curve (e.g. all points identical)
        return float(y[-1]) if y[-1] > 0 else 1e-12
    x = np.linspace(0.0, 1.0, N)
    yn = (y - y[0]) / (y[-1] - y[0])
    return float(max(y[int(np.argmax(x - yn))], 1e-12))


def run_dbscan(Z: np.ndarray) -> MethodResult:
    """DBSCAN with the global eps / min_samples rule above. Deterministic."""
    t0 = time.perf_counter()
    ms = min(min_samples_of(Z.shape[1]), Z.shape[0] - 1)
    eps = knee_eps(Z, ms)
    raw = DBSCAN(eps=eps, min_samples=ms).fit_predict(Z)
    k = int(raw.max()) + 1 if raw.max() >= 0 else 0
    lab = np.where(raw < 0, k, raw).astype(np.int64)          # noise -> one extra group
    n_noise = int((raw < 0).sum())
    return MethodResult("dbscan", lab, k, time.perf_counter() - t0,
                        config={"eps": eps, "min_samples": int(ms), "deterministic": True},
                        extra={"n_noise": n_noise, "noise_fraction": n_noise / Z.shape[0]})