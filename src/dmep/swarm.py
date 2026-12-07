"""SDPS swarm (DESIGN.md 4.8-4.12, Algorithm 4; clarifications C11-C16). No labels, no yaml.

Agent i holds a propensity vector u_i over the m pool points, a velocity v_i, a size gene
kappa_i with its velocity nu_i, and fixed tie-break priorities pi_i. A deterministic top-k
decode turns (u_i, kappa_i) into a set of k pool indices; the fitness scores that set.
Personal and global bests store the decoded SET (mask, k, f), never a position (4.9).

Budget (C11): P * (Tmax + 1) fitness evaluations = P at init + P per generation.
RNG (C13): one np.random.default_rng(seed); the stream never depends on outcomes.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, fields
from typing import NamedTuple

import numpy as np

from .decode import decode, draw_priorities
from .fitness import FitnessConfig, fitness


@dataclass(frozen=True)
class SwarmConfig:
    """Swarm hyper-parameters (4.14). Defaults equal the frozen `swarm:` block of default.yaml.

    The last three fields are ablation switches (C16), all off by default; they are not in the yaml.
    """
    P: int = 30
    Tmax: int = 100
    omega_max: float = 0.9
    omega_min: float = 0.4
    c1: float = 1.5
    c2: float = 1.5
    vmax: float = 2.0
    umax: float = 6.0
    p_mut: float = 0.1
    tau0: float = 1.0
    gumbel_decode: bool = False   # ablation V4
    birth_death: bool = False     # ablation V7 (deferred, raises NotImplementedError)
    swap_refine: bool = False     # ablation V8 (deferred, raises NotImplementedError)

    @classmethod
    def from_dict(cls, d: dict) -> "SwarmConfig":
        """Build from the yaml `swarm:` block. Unknown keys are an error, never ignored."""
        names = {f.name for f in fields(cls)}
        extra = set(d) - names
        if extra:
            raise ValueError(f"unknown swarm config keys: {sorted(extra)}")
        kw = dict(d)
        for key in ("P", "Tmax"):
            if key in kw:
                kw[key] = int(kw[key])
        return cls(**kw)

    def to_dict(self) -> dict:
        """All fields, for the run record."""
        return asdict(self)


def n_evaluations(scfg: SwarmConfig) -> int:
    """Exact budget (C11): P * (Tmax + 1) = 3,030 by default. O(1)."""
    return scfg.P * (scfg.Tmax + 1)


def omega_at(t: int, scfg: SwarmConfig) -> float:
    """Linearly decaying inertia omega_t = omega_max - (omega_max - omega_min) * t / Tmax."""
    return scfg.omega_max - (scfg.omega_max - scfg.omega_min) * t / scfg.Tmax


def sigmoid(z: np.ndarray) -> np.ndarray:
    """Logistic function. u is clipped to +-umax, so exp never overflows. O(m)."""
    return 1.0 / (1.0 + np.exp(-z))


def mask_of(S, m: int) -> np.ndarray:
    """0/1 float indicator x(S) of a set of pool indices. O(m)."""
    x = np.zeros(m, dtype=np.float64)
    x[np.asarray(S, dtype=np.int64)] = 1.0
    return x


def update_agent(u, v, kappa, nu, x_pbest, k_pbest, x_gbest, k_gbest,
                 omega, r1, r2, s1, s2, scfg: SwarmConfig, kmin: int, kmax: int):
    """Section 4.10 update for ONE agent, with the random draws passed in (so it is testable).

    Pulls u towards the INDICATORS of pbest/gbest (through sigmoid(u)), and kappa towards
    their sizes. v and u are clipped; nu is not (only kappa is). O(m).
    Returns (u_new, v_new, kappa_new, nu_new).
    """
    sg = sigmoid(u)
    v_new = omega * v + scfg.c1 * r1 * (x_pbest - sg) + scfg.c2 * r2 * (x_gbest - sg)
    v_new = np.clip(v_new, -scfg.vmax, scfg.vmax)
    u_new = np.clip(u + v_new, -scfg.umax, scfg.umax)
    nu_new = omega * nu + scfg.c1 * s1 * (k_pbest - kappa) + scfg.c2 * s2 * (k_gbest - kappa)
    kappa_new = float(np.clip(kappa + nu_new, kmin, kmax))
    return u_new, v_new, kappa_new, nu_new


def swap_mutation(u: np.ndarray, S: np.ndarray, w_mut: float, w_s: float, w_c: float, p_mut: float):
    """Section 4.11 / C12: with probability p_mut swap u[s] <-> u[c], s a member of S, c a non-member.

    The three uniforms are always drawn by the caller; here they are only mapped:
    swap iff w_mut < p_mut, s = S[floor(w_s * k)], c = sorted non-members[floor(w_c * (m - k))].
    No swap when every pool point is a member. Returns (u, swapped); u is copied. O(m).
    """
    m, k = u.size, S.size
    if not (w_mut < p_mut) or k >= m:
        return u, False
    non = np.setdiff1d(np.arange(m), S, assume_unique=True)        # sorted non-members
    s = int(S[min(int(w_s * k), k - 1)])
    c = int(non[min(int(w_c * non.size), non.size - 1)])
    out = u.copy()
    out[s], out[c] = u[c], u[s]
    return out, True


def init_logit_mean(m: int, fcfg: FitnessConfig) -> float:
    """Section 4.12: mean of the initial u, logit(q) with q = clip(kbar / m, 0.02, 0.5), kbar = (kmin+kmax)/2.

    So an initial agent selects about kbar of the m pool points with the highest u. O(1).
    """
    kbar = 0.5 * (fcfg.kmin + fcfg.kmax)
    q = float(np.clip(kbar / m, 0.02, 0.5))
    return float(np.log(q / (1.0 - q)))


class SwarmResult(NamedTuple):
    S: np.ndarray            # gbest set, sorted pool indices
    f: float                 # gbest fitness
    k: int                   # gbest size
    best_so_far: np.ndarray  # (Tmax+1,) gbest f after generation t (t=0 is the init), C14
    mean_f: np.ndarray       # (Tmax+1,) mean of the P fitness values evaluated in generation t
    gbest_k: np.ndarray      # (Tmax+1,) gbest size after generation t
    evaluations: int         # fitness calls actually made (must equal n_evaluations)
    seconds: float
    config: dict             # SwarmConfig as a dict, for the run record


def _decode_agent(u, kappa, pi, fcfg, tau, G):
    """Deterministic decode, or the V4 Gumbel decode: key = u + tau * G with pi dropped (C16)."""
    if G is None:
        return decode(u, kappa, pi, fcfg.kmin, fcfg.kmax)
    return decode(u + tau * G, kappa, np.zeros_like(pi), fcfg.kmin, fcfg.kmax)


class Population(NamedTuple):
    U: np.ndarray      # (P, m) propensities
    V: np.ndarray      # (P, m) velocities, zero at init
    PI: np.ndarray     # (P, m) tie-break priorities
    KAP: np.ndarray    # (P,) size genes
    NU: np.ndarray     # (P,) size-gene velocities, zero at init
    XP: np.ndarray     # (P, m) 0/1 indicator of each agent's pbest set (at init: its decoded set)
    KP: np.ndarray     # (P,) pbest sizes
    FP: np.ndarray     # (P,) pbest fitnesses (at init: the generation-0 fitnesses)
    evals: int         # fitness calls made (= P)


def init_population(T: np.ndarray, fcfg: FitnessConfig, scfg: SwarmConfig, rng: np.random.Generator) -> Population:
    """Generation 0 (4.12, C13), agent by agent: u ~ N(logit q, 1), kappa ~ U[kmin, kmax], pi,
    [one Gumbel vector, only under V4]; then decode, evaluate, and set pbest := that set.

    Exactly P fitness evaluations. O(P (m + N k)) time, O(P m) memory.
    """
    m, P = T.shape[0], scfg.P
    mu = init_logit_mean(m, fcfg)
    U = np.empty((P, m)); PI = np.empty((P, m)); KAP = np.empty(P)
    XP = np.zeros((P, m)); KP = np.zeros(P, dtype=np.int64); FP = np.empty(P)
    evals = 0
    for i in range(P):
        U[i] = rng.normal(mu, 1.0, m)
        KAP[i] = rng.uniform(fcfg.kmin, fcfg.kmax)
        PI[i] = draw_priorities(rng, m)
        G = rng.gumbel(size=m) if scfg.gumbel_decode else None
        S = _decode_agent(U[i], KAP[i], PI[i], fcfg, scfg.tau0, G)
        FP[i] = fitness(T, S, fcfg); evals += 1
        XP[i] = mask_of(S, m); KP[i] = S.size
    return Population(U, np.zeros((P, m)), PI, KAP, np.zeros(P), XP, KP, FP, evals)


def run_swarm(T: np.ndarray, fcfg: FitnessConfig, scfg: SwarmConfig, seed: int) -> SwarmResult:
    """Algorithm 4. Agents are processed one after another and gbest updates immediately, so
    later agents of the same generation see it (as in the section 8 walkthrough).

    Cost: O(Tmax * P * (m + N k)) time (update and decode O(m), fitness O(N k)), O(P m) memory.
    No N x N matrix is formed; T is only read.
    """
    if scfg.birth_death or scfg.swap_refine:
        raise NotImplementedError("ablations V7 (birth_death) and V8 (swap_refine) are deferred (C16)")
    if scfg.P < 1 or scfg.Tmax < 1:
        raise ValueError("need P >= 1 and Tmax >= 1")
    t_start = time.perf_counter()
    rng = np.random.default_rng(seed)
    m = T.shape[0]
    P, Tmax = scfg.P, scfg.Tmax
    kmin, kmax = fcfg.kmin, fcfg.kmax
    use_g = bool(scfg.gumbel_decode)
    evals = 0

    pop = init_population(T, fcfg, scfg, rng)
    U, V, PI, KAP, NU = pop.U, pop.V, pop.PI, pop.KAP, pop.NU
    XP, KP, FP = pop.XP, pop.KP, pop.FP
    evals = pop.evals
    best = np.empty(Tmax + 1); mean = np.empty(Tmax + 1); gk = np.zeros(Tmax + 1, dtype=np.int64)
    j = int(np.argmin(FP))                                  # first minimum on ties
    XG, kg, fg = XP[j].copy(), int(KP[j]), float(FP[j])
    Sg = np.flatnonzero(XG).astype(np.int64)
    best[0], mean[0], gk[0] = fg, float(FP.mean()), kg

    # ---- generations 1..Tmax
    for t in range(1, Tmax + 1):
        om = omega_at(t, scfg)
        tau = scfg.tau0 * (1.0 - t / Tmax)
        ft = np.empty(P)
        for i in range(P):
            r1 = rng.random(m); r2 = rng.random(m)
            s1, s2 = rng.random(2)
            w_mut, w_s, w_c = rng.random(3)                 # always drawn (C12)
            G = rng.gumbel(size=m) if use_g else None       # only under V4, after all other draws
            U[i], V[i], KAP[i], NU[i] = update_agent(
                U[i], V[i], KAP[i], NU[i], XP[i], KP[i], XG, kg, om, r1, r2, s1, s2, scfg, kmin, kmax)
            S = _decode_agent(U[i], KAP[i], PI[i], fcfg, tau, G)
            U[i], swapped = swap_mutation(U[i], S, w_mut, w_s, w_c, scfg.p_mut)
            if swapped:
                S = _decode_agent(U[i], KAP[i], PI[i], fcfg, tau, G)
            f = fitness(T, S, fcfg); evals += 1
            ft[i] = f
            if f < FP[i]:
                XP[i] = mask_of(S, m); KP[i] = S.size; FP[i] = f
            if f < fg:
                XG = mask_of(S, m); kg = int(S.size); fg = float(f); Sg = np.array(S, dtype=np.int64)
        best[t], mean[t], gk[t] = fg, float(ft.mean()), kg

    if evals != n_evaluations(scfg):
        raise RuntimeError(f"evaluation budget broken: {evals} != {n_evaluations(scfg)}")
    return SwarmResult(Sg, fg, kg, best, mean, gk, evals, time.perf_counter() - t_start, scfg.to_dict())