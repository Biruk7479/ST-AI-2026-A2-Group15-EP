"""DESIGN.md section 13 / C4: the same seed gives identical results, different seeds differ.

Task 3: uses swarm.py's own init_population and run_swarm. Different seeds must change the initial
population and the search trajectory; they need not change the final gbest (on easy data several seeds
reach the same optimum), so that is deliberately not asserted.
"""
import numpy as np
from sklearn.datasets import make_moons

from dmep.decode import decode, draw_priorities
from dmep.fitness import FitnessConfig, fitness_terms
from dmep.pool import precompute
from dmep.swarm import SwarmConfig, init_population, run_swarm

X, _ = make_moons(n_samples=300, noise=0.05, random_state=0)
PRE = precompute(X)
CFG = FitnessConfig.from_N(len(X))
M = len(PRE.C)
SC_INIT = SwarmConfig(P=10)
SC_RUN = SwarmConfig(P=10, Tmax=20)


def reference_initial_sets(seed, P=10):
    """Independent re-implementation of section 4.12 + C13 (u, kappa, pi per agent), decoded and evaluated."""
    rng = np.random.default_rng(seed)
    kbar = (CFG.kmin + CFG.kmax) / 2
    q = np.clip(kbar / M, 0.02, 0.5)
    sets, fs = [], []
    for _ in range(P):
        u = rng.normal(np.log(q / (1 - q)), 1.0, M)
        kappa = rng.uniform(CFG.kmin, CFG.kmax)
        pi = draw_priorities(rng, M)
        S = decode(u, kappa, pi, CFG.kmin, CFG.kmax)
        sets.append(S.tolist())
        fs.append(fitness_terms(PRE.T, S, CFG).f)
    return sets, fs


def swarm_initial_sets(seed, scfg=SC_INIT):
    """swarm.py's own generation-0: the decoded sets (= initial pbest masks) and their fitnesses."""
    pop = init_population(PRE.T, CFG, scfg, np.random.default_rng(seed))
    return [np.flatnonzero(pop.XP[i]).tolist() for i in range(scfg.P)], pop.FP.tolist()


def test_precompute_uses_no_randomness():
    np.random.seed(0)
    a = precompute(X)
    np.random.seed(12345)
    b = precompute(X)
    assert np.array_equal(a.C, b.C) and np.array_equal(a.T, b.T) and a.Lam == b.Lam


def test_swarm_init_matches_the_section_4_12_reference():
    for seed in (0, 7):
        assert swarm_initial_sets(seed) == reference_initial_sets(seed)


def test_same_seed_same_initial_population():
    a, b = swarm_initial_sets(7), swarm_initial_sets(7)
    assert a == b


def test_different_seeds_different_initial_population():
    runs = [swarm_initial_sets(s) for s in range(5)]
    assert len({tuple(r[0][0]) for r in runs}) > 1               # first agent's set differs across seeds
    assert len({tuple(r[1]) for r in runs}) > 1                  # and so do the fitness vectors


def test_swarm_same_seed_same_run():
    a, b = run_swarm(PRE.T, CFG, SC_RUN, 7), run_swarm(PRE.T, CFG, SC_RUN, 7)
    assert a.S.tolist() == b.S.tolist() and a.f == b.f and a.k == b.k
    assert np.array_equal(a.best_so_far, b.best_so_far)
    assert np.array_equal(a.mean_f, b.mean_f) and np.array_equal(a.gbest_k, b.gbest_k)


def test_swarm_different_seeds_different_trajectories():
    runs = [run_swarm(PRE.T, CFG, SC_RUN, s) for s in range(4)]
    assert len({tuple(r.mean_f) for r in runs}) == 4            # the search path depends on the seed
    assert len({tuple(r.best_so_far) for r in runs}) > 1


def test_swarm_gumbel_same_seed_same_run():
    sc = SwarmConfig(P=10, Tmax=20, gumbel_decode=True)
    a, b = run_swarm(PRE.T, CFG, sc, 3), run_swarm(PRE.T, CFG, sc, 3)
    assert a.S.tolist() == b.S.tolist() and np.array_equal(a.mean_f, b.mean_f)