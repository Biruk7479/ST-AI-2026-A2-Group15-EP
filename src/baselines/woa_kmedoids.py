"""WOA-kMedoids baseline (Huang & Tsutsumida, Array 2025; DESIGN.md section 9, clarification C20).

Whale Optimisation Algorithm over k medoid indices. No labels, no yaml. Gets the z-scored data Z, never y.
Choices the paper leaves open are fixed in C20 (W1-W12):
  W1  fitness = sum of Euclidean distances to the nearest medoid on Z (not squared), computed on demand, no n x n matrix
  W2  position = k floats in [0, N-1]; decode = round, clip to [0, N-1]
  W3  duplicate indices after rounding -> replaced by random unused indices, written back into the position
  W4  any cluster with fewer than MIN_CLUSTER points -> fitness +inf (counted in extra["n_infeasible"])
  W5  A, C, p, l are one scalar per whale per iteration
  W6  spiral constant b = 1, l ~ U[-1, 1]
  W7  prey X* = best-so-far whale (elitist)
  W8  synchronous update: every whale moves using the population and prey of the previous iteration
  W9  budget P * (Tmax + 1): evaluate at init, then once per whale per iteration
  W10 selected-k mode: one full run per k in [kmin, kmax], k chosen by Euclidean silhouette (never by own fitness)
  W11 init: k distinct indices uniform, one numpy Generator per run
  W12 final labels: nearest medoid
"""
from __future__ import annotations

import time

import numpy as np
from sklearn.metrics import silhouette_score

from .common import MethodResult

MIN_CLUSTER = 2
B_SPIRAL = 1.0


def decode_position(x: np.ndarray, N: int, rng: np.random.Generator) -> np.ndarray:
    """Round, clip, repair duplicates (W2, W3). Returns k distinct int64 indices. O(k) (+ O(N) only if repairing)."""
    idx = np.clip(np.rint(x), 0, N - 1).astype(np.int64)
    if np.unique(idx).size == idx.size:
        return idx
    seen = set()
    dup = []
    for j, v in enumerate(idx.tolist()):
        if v in seen:
            dup.append(j)
        else:
            seen.add(v)
    free = np.setdiff1d(np.arange(N), idx, assume_unique=False)
    idx[dup] = rng.choice(free, size=len(dup), replace=False)
    return idx


def sum_dist_fitness(Z: np.ndarray, zz: np.ndarray, med: np.ndarray):
    """Sum of Euclidean distances to the nearest medoid; +inf if some cluster has < MIN_CLUSTER points (W1, W4).

    Returns (fitness, nearest-medoid slot per point). O(N k d), memory O(N k); never N x N.
    """
    M = Z[med]
    d2 = zz[:, None] - 2.0 * (Z @ M.T) + (M * M).sum(axis=1)[None, :]
    np.maximum(d2, 0.0, out=d2)
    a = d2.argmin(axis=1)
    f = float(np.sqrt(d2[np.arange(Z.shape[0]), a]).sum())
    if np.bincount(a, minlength=med.size).min() < MIN_CLUSTER:
        return np.inf, a
    return f, a


def whale_step(X: np.ndarray, prey: np.ndarray, a: float, u: np.ndarray, N: int) -> np.ndarray:
    """One synchronous WOA move for the whole population (W5-W8). X is (P, k); u is (P, 5) uniforms.

    columns of u: r1 (for A), r2 (for C), p (branch), l (spiral), j (random whale). O(P k).
    """
    P = X.shape[0]
    A = (2.0 * a * u[:, 0] - a)[:, None]
    C = (2.0 * u[:, 1])[:, None]
    l = (2.0 * u[:, 3] - 1.0)[:, None]
    j = np.minimum((u[:, 4] * P).astype(np.int64), P - 1)
    encircle = (u[:, 2] < 0.5)[:, None]
    explore = np.abs(A) >= 1.0
    lead = np.where(explore, X[j], prey[None, :])                  # random whale if |A| >= 1 else prey
    X_circ = lead - A * np.abs(C * lead - X)
    X_spir = np.abs(prey[None, :] - X) * np.exp(B_SPIRAL * l) * np.cos(2.0 * np.pi * l) + prey[None, :]
    return np.clip(np.where(encircle, X_circ, X_spir), 0.0, N - 1.0)


def run_woa_k(Z: np.ndarray, k: int, seed: int, P: int = 30, Tmax: int = 100) -> MethodResult:
    """WOA-kMedoids for a GIVEN k. Exactly P * (Tmax + 1) fitness evaluations (W9). O(Tmax P N k d)."""
    t0 = time.perf_counter()
    N = Z.shape[0]
    if not 2 <= k < N:
        raise ValueError(f"need 2 <= k < N, got k={k}, N={N}")
    rng = np.random.default_rng(seed)
    zz = (Z * Z).sum(axis=1)
    X = np.empty((P, k))
    for i in range(P):                                              # W11
        X[i] = rng.choice(N, size=k, replace=False)
    fit = np.empty(P)
    evals = n_inf = 0
    prey, prey_f, prey_med = X[0].copy(), np.inf, None
    best = np.empty(Tmax + 1)

    def evaluate(X):
        nonlocal evals, n_inf, prey, prey_f, prey_med
        for i in range(P):
            med = decode_position(X[i], N, rng)
            X[i] = med                                              # W3: write the repaired integers back
            fit[i], _ = sum_dist_fitness(Z, zz, med)
            evals += 1
            n_inf += int(not np.isfinite(fit[i]))
            if fit[i] < prey_f:
                prey_f, prey, prey_med = float(fit[i]), X[i].copy(), med.copy()

    evaluate(X)
    best[0] = prey_f
    for t in range(1, Tmax + 1):
        a = 2.0 - 2.0 * (t - 1) / Tmax                              # linear 2 -> 0 over the run
        X = whale_step(X, prey, a, rng.random((P, 5)), N)
        evaluate(X)
        best[t] = prey_f
    if evals != P * (Tmax + 1):
        raise RuntimeError(f"evaluation budget broken: {evals} != {P * (Tmax + 1)}")
    if prey_med is None:                                            # every whale infeasible, all +inf
        raise RuntimeError(f"WOA found no feasible medoid set for k={k} (all {evals} evaluations infeasible)")
    _, slot = sum_dist_fitness(Z, zz, prey_med)
    return MethodResult("woa_kmedoids_k", slot.astype(np.int64), int(k), time.perf_counter() - t0,
                        medoids=prey_med.astype(np.int64), evaluations=evals, best_so_far=best,
                        config={"k": int(k), "P": P, "Tmax": Tmax, "b": B_SPIRAL, "min_cluster": MIN_CLUSTER,
                                "seed": int(seed)},
                        extra={"f": float(prey_f), "n_infeasible": int(n_inf)})


def run_woa_true_k(Z: np.ndarray, k_true: int, seed: int, P: int = 30, Tmax: int = 100) -> MethodResult:
    """WOA-kMedoids with the true k given as an integer (never the label array)."""
    r = run_woa_k(Z, k_true, seed, P, Tmax)
    return MethodResult("woa_true_k", r.labels, r.k, r.seconds, r.medoids, r.evaluations, r.best_so_far,
                        r.config, r.extra)


def run_woa_ksel(Z: np.ndarray, kmax: int, seed: int, kmin: int = 2, P: int = 30, Tmax: int = 100) -> MethodResult:
    """One full WOA run per k in [kmin, kmax]; keep the k with the best Euclidean silhouette (W10, C10).

    Total budget = (kmax - kmin + 1) * P * (Tmax + 1) evaluations, far more than SDPS gets. Say so in the paper.
    A k whose run is entirely infeasible is skipped and logged. Ties go to the smaller k.
    """
    t0 = time.perf_counter()
    runs, sil, skipped = {}, {}, []
    for k in range(int(kmin), int(kmax) + 1):
        try:
            r = run_woa_k(Z, k, int(np.random.SeedSequence([int(seed), k]).generate_state(1)[0]), P, Tmax)
        except RuntimeError:
            skipped.append(k)
            continue
        runs[k] = r
        sil[k] = float(silhouette_score(Z, r.labels)) if np.unique(r.labels).size > 1 else -1.0
    if not runs:
        raise RuntimeError("WOA-kMedoids: no feasible k")
    k_sel = max(sil, key=lambda k: (sil[k], -k))
    s = runs[k_sel]
    return MethodResult("woa_ksel", s.labels, int(k_sel), time.perf_counter() - t0, s.medoids,
                        sum(r.evaluations for r in runs.values()), s.best_so_far,
                        {"kmin": int(kmin), "kmax": int(kmax), "P": P, "Tmax": Tmax, "seed": int(seed)},
                        extra={"silhouette_by_k": sil, "skipped_k": skipped,
                               "f_by_k": {k: r.extra["f"] for k, r in runs.items()},
                               "n_infeasible": sum(r.extra["n_infeasible"] for r in runs.values())})