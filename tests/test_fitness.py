import itertools

import numpy as np
import pytest

from dmep.fitness import FitnessConfig, assign, fitness, fitness_terms, kmax_of, n_min_of
from tests.ref_utils import ref_fitness, toy_table

TOY = FitnessConfig(kmin=2, kmax=3, n_min=2, lam=1.0, eps=1e-3)   # section 8 toy overrides


@pytest.mark.parametrize("N,kmax,n_min", [(100, 10, 5), (500, 23, 5), (5_000, 30, 50), (100_000, 30, 1000), (700, 27, 7)])
def test_config_formulas(N, kmax, n_min):
    assert kmax_of(N) == kmax and n_min_of(N) == n_min
    cfg = FitnessConfig.from_N(N)
    assert (cfg.kmin, cfg.kmax, cfg.n_min, cfg.lam, cfg.eps) == (2, kmax, n_min, 1.0, 1e-3)


# ---- section 8 numbers -------------------------------------------------------------------
def test_toy_initial_agent_1():
    r = fitness_terms(toy_table(), [0, 2], TOY)
    assert r.ms == pytest.approx(0.9) and r.pen == 0.0 and r.n.tolist() == [3, 3]
    assert r.f == pytest.approx(-0.89933, abs=5e-6)


def test_toy_initial_agent_2():
    r = fitness_terms(toy_table(), [0, 1, 2], TOY)
    assert r.ms == pytest.approx(0.86667, abs=5e-6) and r.pen == pytest.approx(0.16667, abs=5e-6)
    assert r.n.tolist() == [1, 2, 3]
    assert r.f == pytest.approx(-0.69900, abs=5e-6)


def test_toy_true_optimum():
    r = fitness_terms(toy_table(), [1, 3], TOY)
    assert r.ms == pytest.approx(0.93333, abs=5e-6) and r.f == pytest.approx(-0.93267, abs=5e-6)
    best = min((c for k in (2, 3) for c in itertools.combinations(range(4), k)), key=lambda S: fitness(toy_table(), S, TOY))
    assert best == (1, 3)


def test_component_without_medoid_ties_go_to_lowest_pool_index():
    # S = {c1, c2} both in group A: x4..x6 have a = b = Lambda -> s = 0, and the tie goes to c1 (row 0)
    r = fitness_terms(toy_table(), [1, 0], TOY)         # unsorted input on purpose
    assert r.ms == pytest.approx(2.5 / 6)
    assert r.n.tolist() == [4, 2]


# ---- invariances and edge cases ----------------------------------------------------------
def test_order_of_S_does_not_matter_even_with_ties():
    rng = np.random.default_rng(0)
    T = rng.integers(0, 4, size=(8, 50)).astype(np.float32)       # lots of exact ties
    cfg = FitnessConfig.from_N(50)
    for _ in range(20):
        S = rng.choice(8, size=rng.integers(2, 7), replace=False)
        base = fitness_terms(T, S, cfg)
        for _ in range(3):
            other = fitness_terms(T, rng.permutation(S), cfg)
            assert other.f == base.f and other.n.tolist() == base.n.tolist()


def test_k_below_two_rejected():
    with pytest.raises(ValueError):
        fitness(toy_table(), [1], TOY)


def test_all_zero_columns_give_zero_not_nan():
    T = np.zeros((4, 12), dtype=np.float32)
    r = fitness_terms(T, [0, 1], FitnessConfig.from_N(12))
    assert np.isfinite(r.f) and r.ms == 0.0


def test_penalty_for_undersized_cluster():
    # one medoid owns a single point, n_min = 5 -> that cluster contributes 1 - 1/5
    T = np.array([[0, 5, 5, 5, 5, 5], [9, 0, 1, 1, 1, 1]], dtype=np.float32)
    r = fitness_terms(T, [0, 1], FitnessConfig(kmin=2, kmax=10, n_min=5))
    assert r.n.tolist() == [1, 5]
    assert r.pen == pytest.approx((1 - 1 / 5) / 2)


def test_assign_matches_cluster_sizes():
    rng = np.random.default_rng(1)
    T = rng.random((10, 40)).astype(np.float32)
    S = [7, 2, 5]
    Ss, lab = assign(T, S)
    assert Ss.tolist() == [2, 5, 7]
    assert np.bincount(lab, minlength=3).tolist() == fitness_terms(T, S, FitnessConfig.from_N(40)).n.tolist()


# ---- against the slow reference ----------------------------------------------------------
@pytest.mark.parametrize("kind", ["ties", "continuous"])
@pytest.mark.parametrize("seed", range(5))
def test_matches_slow_reference(seed, kind):
    rng = np.random.default_rng(seed)
    m, N = 12, 60
    if kind == "ties":
        T = rng.integers(0, 5, size=(m, N)).astype(np.float32)
        T[rng.random((m, N)) < 0.2] = 10.0                          # Lambda-like cap, creates many equal pairs
    else:
        T = (rng.random((m, N)) * 3).astype(np.float32)
    cfg = FitnessConfig(kmin=2, kmax=9, n_min=5)
    for _ in range(25):
        S = rng.choice(m, size=rng.integers(2, 10), replace=False)
        got = fitness_terms(T, S, cfg)
        f, ms, pen, n = ref_fitness(T, S, cfg.n_min, cfg.kmax, cfg.lam, cfg.eps)
        assert got.f == pytest.approx(f, abs=1e-12)
        assert got.ms == pytest.approx(ms, abs=1e-12)
        assert got.pen == pytest.approx(pen, abs=1e-12)
        assert got.n.tolist() == n