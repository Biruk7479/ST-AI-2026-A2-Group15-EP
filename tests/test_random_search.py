"""DESIGN.md Algorithm 5, C11, C14, C15: random search samples feasible sets uniformly, at exactly the swarm's budget."""
from pathlib import Path

import numpy as np
import pytest
from sklearn.datasets import make_moons

from baselines import random_search as rs
from baselines.random_search import run_random_search, sample_set
from dmep.fitness import FitnessConfig, fitness
from dmep.pool import precompute
from dmep.swarm import SwarmConfig, SwarmResult, n_evaluations, run_swarm

from .test_no_labels import find_violations

X, _ = make_moons(n_samples=300, noise=0.05, random_state=0)
PRE = precompute(X)
CFG = FitnessConfig.from_N(len(X))
M = PRE.T.shape[0]


@pytest.fixture
def count_fitness(monkeypatch):
    calls = []
    real = rs.fitness

    def wrapped(T, S, cfg):
        calls.append(1)
        return real(T, S, cfg)
    monkeypatch.setattr(rs, "fitness", wrapped)
    return calls


# ---- sampler (C15) -----------------------------------------------------------------------------
def test_sample_set_is_feasible_sorted_and_distinct():
    rng = np.random.default_rng(0)
    for _ in range(500):
        S = sample_set(rng, 100, 2, 10)
        assert S.dtype == np.int64 and 2 <= S.size <= 10
        assert S.tolist() == sorted(set(S.tolist())) and S.min() >= 0 and S.max() < 100


def test_sample_set_k_is_uniform_on_kmin_to_kmax():
    rng = np.random.default_rng(1)
    ks = np.array([sample_set(rng, 100, 2, 5).size for _ in range(20000)])
    counts = np.bincount(ks, minlength=6)[2:6]
    assert (np.abs(counts - 5000) < 300).all(), counts          # expected 5000 each, sigma about 61


def test_sample_set_subset_is_uniform_over_pool_points():
    rng = np.random.default_rng(2)
    hits = np.zeros(100)
    for _ in range(20000):
        hits[sample_set(rng, 100, 2, 5)] += 1
    expected = 20000 * 3.5 / 100                                  # E[k] = 3.5
    assert (np.abs(hits - expected) < 150).all(), (hits.min(), hits.max())


def test_sample_set_caps_k_at_pool_size_and_rejects_tiny_pool():
    rng = np.random.default_rng(3)
    assert {sample_set(rng, 3, 2, 30).size for _ in range(200)} == {2, 3}
    with pytest.raises(ValueError):
        sample_set(rng, 1, 2, 30)


def test_sample_set_consumes_the_same_stream_whatever_k_is():
    a, b = np.random.default_rng(4), np.random.default_rng(4)
    for _ in range(50):
        sample_set(a, 60, 2, 8)
    for _ in range(50):
        b.random(); b.random(60)
    assert a.bit_generator.state == b.bit_generator.state


# ---- budget (C11) and logs (C14) ---------------------------------------------------------------
def test_default_budget_is_exactly_3030_fitness_calls(count_fitness):
    r = run_random_search(PRE.T, CFG, SwarmConfig(), 0)
    assert len(count_fitness) == r.evaluations == n_evaluations(SwarmConfig()) == 3030


def test_budget_equals_the_swarms_for_any_config(count_fitness):
    sc = SwarmConfig(P=7, Tmax=11)
    r = run_random_search(PRE.T, CFG, sc, 0)
    assert len(count_fitness) == r.evaluations == run_swarm(PRE.T, CFG, sc, 0).evaluations == 7 * 12


def test_logs_have_one_entry_per_block_and_are_consistent():
    sc = SwarmConfig(P=8, Tmax=15)
    r = run_random_search(PRE.T, CFG, sc, 2)
    assert isinstance(r, SwarmResult)
    for arr in (r.best_so_far, r.mean_f, r.gbest_k):
        assert arr.shape == (sc.Tmax + 1,)
    assert (np.diff(r.best_so_far) <= 0).all() and r.best_so_far[-1] == r.f
    assert (r.mean_f >= r.best_so_far - 1e-12).all()             # best-so-far is <= every f in the block
    assert r.gbest_k[-1] == r.k == r.S.size and CFG.kmin <= r.k <= min(CFG.kmax, M)
    assert r.S.tolist() == sorted(set(r.S.tolist())) and r.S.min() >= 0 and r.S.max() < M
    assert fitness(PRE.T, r.S, CFG) == r.f
    assert r.config == {"method": "random_search", "P": 8, "Tmax": 15}


# ---- seeds -------------------------------------------------------------------------------------
def test_same_seed_same_run_and_different_seeds_differ():
    sc = SwarmConfig(P=10, Tmax=20)
    a, b = run_random_search(PRE.T, CFG, sc, 7), run_random_search(PRE.T, CFG, sc, 7)
    assert a.S.tolist() == b.S.tolist() and a.f == b.f
    assert np.array_equal(a.best_so_far, b.best_so_far) and np.array_equal(a.mean_f, b.mean_f)
    runs = [run_random_search(PRE.T, CFG, sc, s) for s in range(4)]
    assert len({tuple(r.mean_f) for r in runs}) == 4


# ---- labels ------------------------------------------------------------------------------------
def test_random_search_has_no_label_access():
    src = Path(rs.__file__).read_text()
    assert find_violations(src) == []