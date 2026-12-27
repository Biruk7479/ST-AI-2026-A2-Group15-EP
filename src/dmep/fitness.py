"""Exact fitness (DESIGN.md 4.5, 4.6). All N points, no batches, no labels, no RNG.

f(S) = -MS(S) + lambda * Pen(S) + eps * |S| / kmax      (minimised)
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np


def kmax_of(N: int) -> int:
    """kmax = min(ceil(sqrt(N)), 30)."""
    return int(min(math.ceil(math.sqrt(N)), 30))


def n_min_of(N: int) -> int:
    """n_min = max(5, floor(0.01 N)); integer division avoids float round-off in 0.01 * N."""
    return int(max(5, N // 100))


@dataclass(frozen=True)
class FitnessConfig:
    kmin: int
    kmax: int
    n_min: int
    lam: float = 1.0
    eps: float = 1e-3
    valley: object = None      # a valley.ValleyTable switches to the density-valley objective (Section 3.4)

    @classmethod
    def from_N(cls, N: int) -> "FitnessConfig":
        return cls(kmin=2, kmax=kmax_of(N), n_min=n_min_of(N))


class FitnessTerms(NamedTuple):
    f: float          # the objective (lower is better)
    ms: float         # mean geodesic silhouette over all N points
    pen: float        # undersized-cluster penalty
    n: np.ndarray     # cluster sizes, one per row of sorted S


def fitness_terms(T: np.ndarray, S, cfg: FitnessConfig) -> FitnessTerms:
    """Fitness of the pool subset S (indices into the rows of T), with its three terms.

    S is sorted ascending first (clarification C1), so "ties: lowest row index" means
    "lowest pool index" and f depends only on the set, never on the order it was given in.
    """
    if cfg.valley is not None:
        return cfg.valley.terms(T, S, cfg)
    S = np.sort(np.asarray(S, dtype=np.int64))
    k = S.size
    if k < 2:
        raise ValueError("fitness needs |S| >= 2")
    D = T[S]                                   # (k, N) gather
    own = D.argmin(axis=0)                     # first minimum = lowest row index on ties
    P = np.partition(D, 1, axis=0)             # rows 0 and 1 hold the two smallest entries per column
    a = P[0].astype(np.float64)
    b = P[1].astype(np.float64)                # b >= a, so max(a, b) == b
    s = np.divide(b - a, b, out=np.zeros_like(b), where=b > 0.0)   # 0/0 -> 0
    ms = float(s.mean())
    n = np.bincount(own, minlength=k)
    pen = float(np.maximum(0.0, 1.0 - n / cfg.n_min).mean())
    f = -ms + cfg.lam * pen + cfg.eps * k / cfg.kmax
    return FitnessTerms(float(f), ms, pen, n)


def fitness(T: np.ndarray, S, cfg: FitnessConfig) -> float:
    """Objective value only."""
    return fitness_terms(T, S, cfg).f


def assign(T: np.ndarray, S) -> tuple[np.ndarray, np.ndarray]:
    """Geodesic-Voronoi partition P(S): returns (S_sorted, labels), labels in 0..k-1.

    labels[i] is the row (of sorted S) of the nearest medoid; the medoid's pool index is
    S_sorted[labels[i]]. Same tie rule as fitness_terms.
    """
    S = np.sort(np.asarray(S, dtype=np.int64))
    return S, T[S].argmin(axis=0)