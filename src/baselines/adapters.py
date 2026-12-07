"""Wrap SDPS and random search in the common MethodResult (Task 4b). No labels, no yaml.

Both searches work on the pool table T of one `precompute` call; the partition is the geodesic-Voronoi partition of
the final set (fitness.assign). `seconds` here is the SEARCH time only; the precompute time (graph, pool, table,
about the same for every seed) is logged separately by the runner, and the scaling study reports both.
"""
from __future__ import annotations

import numpy as np

from dmep.fitness import FitnessConfig, assign
from dmep.swarm import SwarmConfig, SwarmResult, run_swarm
from baselines.random_search import run_random_search

from .common import MethodResult


def _wrap(method: str, res: SwarmResult, pre, seed: int) -> MethodResult:
    _, lab = assign(pre.T, res.S)
    return MethodResult(method, lab.astype(np.int64), int(res.k), float(res.seconds),
                        medoids=pre.C[res.S].astype(np.int64), evaluations=int(res.evaluations),
                        best_so_far=np.asarray(res.best_so_far, dtype=np.float64),
                        config={**res.config, "seed": int(seed)},
                        extra={"f": float(res.f), "mean_f": res.mean_f.tolist(), "gbest_k": res.gbest_k.tolist()})


def run_sdps(pre, fcfg: FitnessConfig, scfg: SwarmConfig, seed: int) -> MethodResult:
    """SDPS (ours): the swarm of section 4 on the precomputed table. O(Tmax P (m + N k))."""
    return _wrap("sdps", run_swarm(pre.T, fcfg, scfg, seed), pre, seed)


def run_random(pre, fcfg: FitnessConfig, scfg: SwarmConfig, seed: int) -> MethodResult:
    """Random search, same fitness, table and exact budget as SDPS (Algorithm 5, C15)."""
    return _wrap("random_search", run_random_search(pre.T, fcfg, scfg, seed), pre, seed)

def run_dmep(pre, fcfg: FitnessConfig, ecfg, seed: int, method: str = "dmep") -> MethodResult:
    """DM-EP (proposed): Evolutionary Programming on the same table, fitness and budget as SDPS."""
    from dmep.ep import run_ep
    res = run_ep(pre.T, pre.C, pre.rho[pre.C], fcfg, ecfg, seed)
    _, lab = assign(pre.T, res.S)
    return MethodResult(method, lab.astype(np.int64), int(res.k), float(res.seconds),
                        medoids=pre.C[res.S].astype(np.int64), evaluations=int(res.evaluations),
                        best_so_far=np.asarray(res.best_so_far, dtype=np.float64),
                        config={**res.config, "seed": int(seed)},
                        extra={"f": float(res.f), "mean_f": res.mean_f.tolist(), "gbest_k": res.gbest_k.tolist(),
                               "sigma_mean": res.sigma_mean.tolist(), "pool_size": int(pre.C.size)})
