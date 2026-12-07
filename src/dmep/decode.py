"""Deterministic decode (DESIGN.md 4.7): (u, kappa, pi) -> a feasible pool subset. No labels."""
from __future__ import annotations

import numpy as np

TIE_SCALE = 1e-6  # key = u + 1e-6 * pi: pi only ever breaks (near-)ties of u


def draw_priorities(rng: np.random.Generator, m: int) -> np.ndarray:
    """Per-agent fixed tie-break priorities pi in [0, 1)^m, drawn once at init from the seed."""
    return rng.random(m)


def effective_k(kappa: float, kmin: int, kmax: int, m: int) -> int:
    """k = clip(round(kappa), kmin, min(kmax, m)).

    round() is round-half-to-even (clarification C7); the cap at the pool size m only matters
    when m < kmax, i.e. for tiny N (C8).
    """
    if m < kmin:
        raise ValueError(f"pool size m={m} is smaller than kmin={kmin}")
    return int(np.clip(np.rint(kappa), kmin, min(kmax, m)))


def top_k(key: np.ndarray, k: int) -> np.ndarray:
    """Indices of the k largest entries of key, sorted ascending (clarification C1)."""
    idx = np.argpartition(-key, k - 1)[:k]
    return np.sort(idx)


def decode(u: np.ndarray, kappa: float, pi: np.ndarray, kmin: int, kmax: int) -> np.ndarray:
    """Top-k decode. Always returns k distinct pool indices with kmin <= k <= min(kmax, m)."""
    key = u + TIE_SCALE * pi
    k = effective_k(kappa, kmin, kmax, key.size)
    return top_k(key, k)