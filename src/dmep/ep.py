"""DM-EP: Density-aware Medoid Evolutionary Programming. No labels, no yaml.

Evolutionary Programming (Fogel) over variable-size sets of medoids drawn from the candidate pool of `pool.py`.
It uses the same geodesic table T, the same fitness and the same number of evaluations as SDPS and random search,
so the three differ only in how they search.

Individual: (S, sigma). S is a sorted set of k pool indices, kmin <= k <= min(kmax, m); sigma > 0 is a step size
measured in "pool neighbours along the graph".
Offspring: every parent makes exactly one child, by mutation only (no crossover):
  1. self-adaptation   sigma' = clip(sigma * exp(tau * N(0, 1)), sigma_min, sigma_max)
  2. with prob p_struct, ONE structural move:
       birth  add a non-member pool point c, chosen with probability proportional to rho_c * delta_c, where
              delta_c is the geodesic distance from c to the nearest current medoid (the density-peak score
              gamma = rho * delta of DPC, measured against the current medoids);
       death  remove the medoid whose cluster is smallest (sizes from the parent's own evaluation);
     otherwise a displacement: each medoid moves with prob 1/k (at least one moves); a moving medoid s jumps to
     the r-th nearest non-member pool point along the graph, r = max(1, ceil(|N(0, 1)| * sigma')).
Selection: (mu + mu) stochastic q-tournament. Each of the 2 mu individuals meets q random opponents and scores a
win for every opponent with a fitness no better than its own; the mu with most wins survive (ties: lower f).
The best individual always wins all q meetings, so it always survives (elitism).

Budget: mu * (G + 1) evaluations = mu at init + mu per generation (3,030 for mu = 30, G = 100, as SDPS).
RNG: one np.random.default_rng(seed).
"""
from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass, fields
from typing import NamedTuple

import numpy as np

from .fitness import FitnessConfig, fitness_terms


@dataclass(frozen=True)
class EPConfig:
    """DM-EP hyper-parameters. Defaults are fixed for every dataset; the switches are for the ablations."""
    mu: int = 30                 # parents (= offspring per generation)
    G: int = 100                 # generations
    q: int = 10                  # tournament opponents
    p_struct: float = 0.2        # probability of a birth/death move instead of a displacement
    sigma_init: float = 2.0      # initial step (pool neighbours)
    sigma_min: float = 1.0
    sigma_max: float = 0.0       # 0 -> max(2, m / 4)
    tau: float = 0.0             # 0 -> 1 / sqrt(2 sqrt(kmax))
    self_adapt: bool = True      # ablation: False keeps sigma = sigma_init
    guided_move: bool = True     # ablation: False moves a medoid to a uniformly random non-member
    guided_birth: bool = True    # ablation: False adds a uniformly random non-member
    structural: bool = True      # ablation: False never changes k (k stays at its initial value)
    k_fixed: int = 0             # > 0: every individual has exactly this many medoids; structural moves off

    @classmethod
    def from_dict(cls, d: dict) -> "EPConfig":
        names = {f.name for f in fields(cls)}
        extra = set(d) - names
        if extra:
            raise ValueError(f"unknown ep config keys: {sorted(extra)}")
        kw = dict(d)
        for key in ("mu", "G", "q", "k_fixed"):
            if key in kw:
                kw[key] = int(kw[key])
        return cls(**kw)

    def to_dict(self) -> dict:
        return asdict(self)


def n_evaluations(ecfg: EPConfig) -> int:
    """mu * (G + 1)."""
    return ecfg.mu * (ecfg.G + 1)


def tau_of(kmax: int) -> float:
    """Learning rate rule tau = 1 / sqrt(2 sqrt(kmax)) (about 0.30 for kmax = 30)."""
    return 1.0 / math.sqrt(2.0 * math.sqrt(kmax))


class EPResult(NamedTuple):
    S: np.ndarray            # best set, sorted pool indices
    f: float
    k: int
    best_so_far: np.ndarray  # (G+1,) best f after generation t (t = 0 is the initial population)
    mean_f: np.ndarray       # (G+1,) mean f of the mu individuals evaluated in generation t
    gbest_k: np.ndarray      # (G+1,) size of the best set after generation t
    sigma_mean: np.ndarray   # (G+1,) mean step size of the surviving parents
    evaluations: int
    seconds: float
    config: dict


class PoolGeometry(NamedTuple):
    D: np.ndarray            # (m, m) geodesic distance between pool points (unreachable = Lambda)
    NB: np.ndarray           # (m, m) row s: pool indices sorted by distance from s (s itself first)
    rho: np.ndarray          # (m,) kNN density of each pool point


def pool_geometry(T: np.ndarray, pool_idx: np.ndarray, rho_pool: np.ndarray) -> PoolGeometry:
    """Pool-to-pool distances are columns of the table T that already exists: T[:, C]. O(m^2 log m)."""
    D = np.asarray(T[:, np.asarray(pool_idx, dtype=np.int64)], dtype=np.float64)
    D = np.minimum(D, D.T)                                   # exact geodesics are symmetric; remove float32 noise
    NB = np.argsort(D, axis=1, kind="stable")
    return PoolGeometry(D, NB, np.asarray(rho_pool, dtype=np.float64))


def _nonmembers(m: int, S: np.ndarray) -> np.ndarray:
    mask = np.ones(m, dtype=bool)
    mask[S] = False
    return np.flatnonzero(mask)


def _move(s: int, members: set, sigma: float, geo: PoolGeometry, rng, guided: bool, m: int) -> int:
    """New pool index for medoid s: the r-th nearest non-member along the graph, or a random one (ablation)."""
    if not guided:
        non = np.array([c for c in range(m) if c not in members], dtype=np.int64)
        return int(non[int(rng.random() * non.size) % non.size])
    r = max(1, int(math.ceil(abs(rng.standard_normal()) * sigma)))
    seen = 0
    last = -1
    for c in geo.NB[s]:
        c = int(c)
        if c in members:
            continue
        seen += 1
        last = c
        if seen == r:
            return c
    return last                                              # fewer than r non-members: the farthest one


def _birth(S: np.ndarray, geo: PoolGeometry, rng, guided: bool, m: int) -> int:
    """Density-peak birth: P(c) proportional to rho_c * min_{s in S} D[s, c] over non-members c."""
    non = _nonmembers(m, S)
    if guided:
        delta = geo.D[np.ix_(S, non)].min(axis=0)
        w = geo.rho[non] * delta
        tot = w.sum()
        if tot > 0 and np.isfinite(tot):
            u = rng.random() * tot
            j = int(np.searchsorted(np.cumsum(w), u, side="right"))
            return int(non[min(j, non.size - 1)])
    return int(non[int(rng.random() * non.size) % non.size])


def mutate(S: np.ndarray, sizes: np.ndarray, sigma: float, geo: PoolGeometry, fcfg: FitnessConfig,
           ecfg: EPConfig, tau: float, smax: float, rng: np.random.Generator):
    """One child of the parent (S, sigma). `sizes` are the parent's cluster sizes, aligned with sorted S.

    Returns (S_child sorted, sigma_child, kind) with kind in {"move", "birth", "death"}. O(m k).
    """
    m = geo.D.shape[0]
    k = S.size
    kmax = min(fcfg.kmax, m)
    if ecfg.self_adapt:
        sigma = float(np.clip(sigma * math.exp(tau * rng.standard_normal()), ecfg.sigma_min, smax))
    if ecfg.structural and ecfg.k_fixed <= 0 and rng.random() < ecfg.p_struct:
        can_birth, can_death = k < kmax, k > fcfg.kmin
        coin = rng.random()
        if can_birth and (coin < 0.5 or not can_death):
            c = _birth(S, geo, rng, ecfg.guided_birth, m)
            return np.sort(np.append(S, c)), sigma, "birth"
        if can_death:
            j = int(np.argmin(sizes))                        # first minimum: lowest pool index on ties
            return np.delete(S, j), sigma, "death"
    members = set(int(x) for x in S)
    if len(members) >= m:                                    # every pool point is a medoid: nothing to move to
        return S.copy(), sigma, "move"
    pick = rng.random(k) < 1.0 / k
    if not pick.any():
        pick[int(rng.random() * k) % k] = True
    child = S.copy()
    for j in np.flatnonzero(pick):
        s = int(child[j])
        c = _move(s, members, sigma, geo, rng, ecfg.guided_move, m)
        members.discard(s)
        members.add(c)
        child[j] = c
    return np.sort(child), sigma, "move"


def tournament_survivors(F: np.ndarray, mu: int, q: int, rng: np.random.Generator) -> np.ndarray:
    """(mu + mu) q-tournament. F holds the 2 mu fitness values (lower is better). Returns mu indices. O(mu q)."""
    n = F.size
    opp = (rng.random((n, q)) * n).astype(np.int64)
    wins = (F[:, None] <= F[opp]).sum(axis=1)
    order = np.lexsort((F, -wins))                           # most wins first, then lower f
    return order[:mu]


def _random_set(rng, m: int, kmin: int, kmax: int, k_fixed: int) -> np.ndarray:
    if k_fixed > 0:
        k = k_fixed
    else:
        n_k = min(kmax, m) - kmin + 1
        k = kmin + min(int(rng.random() * n_k), n_k - 1)
    keys = rng.random(m)
    return np.sort(np.argpartition(keys, k - 1)[:k]).astype(np.int64)


def run_ep(T: np.ndarray, pool_idx: np.ndarray, rho_pool: np.ndarray, fcfg: FitnessConfig, ecfg: EPConfig,
           seed: int) -> EPResult:
    """DM-EP on the precomputed table T (m x N). Cost O(G mu (m k + N k)) time, O(m^2 + mu k) memory.

    No N x N matrix is formed; T is only read. pool_idx are the data indices of the pool (only used for
    T[:, pool_idx]), rho_pool their kNN densities.
    """
    t_start = time.perf_counter()
    if ecfg.mu < 1 or ecfg.G < 1 or ecfg.q < 1:
        raise ValueError("need mu, G, q >= 1")
    rng = np.random.default_rng(seed)
    m = T.shape[0]
    geo = pool_geometry(T, pool_idx, rho_pool)
    kmax_eff = min(fcfg.kmax, m)
    if ecfg.k_fixed > 0 and not fcfg.kmin <= ecfg.k_fixed <= kmax_eff:
        raise ValueError(f"k_fixed={ecfg.k_fixed} outside [{fcfg.kmin}, {kmax_eff}]")
    tau = ecfg.tau if ecfg.tau > 0 else tau_of(fcfg.kmax)
    smax = ecfg.sigma_max if ecfg.sigma_max > 0 else max(2.0, m / 4.0)
    mu, G = ecfg.mu, ecfg.G
    evals = 0

    pop_S, pop_sig, pop_f, pop_n = [], np.empty(mu), np.empty(mu), []
    for i in range(mu):
        S = _random_set(rng, m, fcfg.kmin, fcfg.kmax, ecfg.k_fixed)
        ft = fitness_terms(T, S, fcfg); evals += 1
        pop_S.append(S); pop_sig[i] = ecfg.sigma_init; pop_f[i] = ft.f; pop_n.append(ft.n)
    best = np.empty(G + 1); mean = np.empty(G + 1); gk = np.zeros(G + 1, dtype=np.int64); sm = np.empty(G + 1)
    b = int(np.argmin(pop_f))
    best[0], mean[0], gk[0], sm[0] = pop_f[b], pop_f.mean(), pop_S[b].size, pop_sig.mean()

    for t in range(1, G + 1):
        kid_S, kid_sig, kid_f, kid_n = [], np.empty(mu), np.empty(mu), []
        for i in range(mu):
            S, sg, _ = mutate(pop_S[i], pop_n[i], pop_sig[i], geo, fcfg, ecfg, tau, smax, rng)
            ft = fitness_terms(T, S, fcfg); evals += 1
            kid_S.append(S); kid_sig[i] = sg; kid_f[i] = ft.f; kid_n.append(ft.n)
        all_S, all_n = pop_S + kid_S, pop_n + kid_n
        all_sig, all_f = np.concatenate([pop_sig, kid_sig]), np.concatenate([pop_f, kid_f])
        keep = tournament_survivors(all_f, mu, ecfg.q, rng)
        pop_S = [all_S[j] for j in keep]; pop_n = [all_n[j] for j in keep]
        pop_sig, pop_f = all_sig[keep], all_f[keep]
        b = int(np.argmin(pop_f))
        best[t], mean[t], gk[t], sm[t] = pop_f[b], kid_f.mean(), pop_S[b].size, pop_sig.mean()

    if evals != n_evaluations(ecfg):
        raise RuntimeError(f"evaluation budget broken: {evals} != {n_evaluations(ecfg)}")
    b = int(np.argmin(pop_f))
    return EPResult(pop_S[b].copy(), float(pop_f[b]), int(pop_S[b].size), best, mean, gk, sm, evals,
                    time.perf_counter() - t_start, ecfg.to_dict())
