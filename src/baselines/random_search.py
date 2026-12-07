"""Random-search baseline (DESIGN.md Algorithm 5; clarifications C11, C14, C15). No labels, no yaml.

Same fitness, same pool table T, same budget P * (Tmax + 1) and same result type as sdps.swarm.run_swarm,
so the two are compared at an exactly equal number of fitness evaluations (section 9).

Each sample is: k uniform on the integers kmin..min(kmax, m), then a uniform random k-subset of the pool
(C15). Only rng.random() is used, so the stream does not depend on the numpy version.
"""
from __future__ import annotations

import time

import numpy as np

from dmep.fitness import FitnessConfig, fitness
from dmep.swarm import SwarmConfig, SwarmResult, n_evaluations


def sample_set(rng: np.random.Generator, m: int, kmin: int, kmax: int) -> np.ndarray:
    """One uniform random feasible set: k ~ U{kmin..min(kmax, m)}, then a uniform k-subset of range(m).

    The subset is the k smallest of m iid uniforms (every k-subset is equally likely).
    Always draws 1 + m uniforms, whatever k is. Returns sorted distinct int64 indices. O(m).
    """
    if m < kmin:
        raise ValueError(f"pool size m={m} is smaller than kmin={kmin}")
    n_k = min(kmax, m) - kmin + 1
    k = kmin + min(int(rng.random() * n_k), n_k - 1)
    keys = rng.random(m)
    return np.sort(np.argpartition(keys, k - 1)[:k]).astype(np.int64)


def run_random_search(T: np.ndarray, fcfg: FitnessConfig, scfg: SwarmConfig, seed: int) -> SwarmResult:
    """Algorithm 5 with C14 logging: P * (Tmax + 1) samples in Tmax + 1 blocks of P.

    Entry b of each log array covers block b (block 0 = the first P samples), so the curves line up with
    SDPS generations: best-so-far f, mean f of the P samples in that block, size of the best set so far.
    Uses strict < (a tie keeps the earlier set), like the swarm.

    Cost: O((Tmax + 1) P (m + N k)) time, O(m) memory. No N x N matrix; T is only read.
    """
    t_start = time.perf_counter()
    rng = np.random.default_rng(seed)
    m = T.shape[0]
    P, Tmax = scfg.P, scfg.Tmax
    if P < 1 or Tmax < 1:
        raise ValueError("need P >= 1 and Tmax >= 1")
    best = np.empty(Tmax + 1); mean = np.empty(Tmax + 1); gk = np.zeros(Tmax + 1, dtype=np.int64)
    fg, Sg, evals = np.inf, None, 0
    for b in range(Tmax + 1):
        fb = np.empty(P)
        for i in range(P):
            S = sample_set(rng, m, fcfg.kmin, fcfg.kmax)
            f = fitness(T, S, fcfg); evals += 1
            fb[i] = f
            if f < fg:
                fg, Sg = float(f), S
        best[b], mean[b], gk[b] = fg, float(fb.mean()), Sg.size
    if evals != n_evaluations(scfg):
        raise RuntimeError(f"evaluation budget broken: {evals} != {n_evaluations(scfg)}")
    return SwarmResult(Sg, fg, int(Sg.size), best, mean, gk, evals, time.perf_counter() - t_start,
                       {"method": "random_search", "P": P, "Tmax": Tmax})