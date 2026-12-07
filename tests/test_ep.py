"""DM-EP engine (src/dmep/ep.py) and the reference baselines (src/baselines/reference.py)."""
import numpy as np
import pytest
from sklearn.datasets import make_blobs, make_moons
from sklearn.metrics import adjusted_rand_score

from baselines.reference import (run_dpc_true_k, run_fasterpam_true_k, run_hdbscan,
                                 run_spectral_true_k)
from dmep.ep import (EPConfig, PoolGeometry, mutate, n_evaluations, pool_geometry, run_ep, tau_of,
                     tournament_survivors)
from dmep.fitness import FitnessConfig, assign, fitness_terms
from dmep.pool import precompute

SMALL = EPConfig(mu=8, G=10, q=4)


@pytest.fixture(scope="module")
def moons():
    X, y = make_moons(n_samples=300, noise=0.05, random_state=0)
    pre = precompute(X, K=10, p=2.0)
    return X, y, pre, FitnessConfig.from_N(300)


def go(pre, fcfg, ecfg=SMALL, seed=0):
    return run_ep(pre.T, pre.C, pre.rho[pre.C], fcfg, ecfg, seed)


def test_budget_and_logs(moons):
    _, _, pre, fcfg = moons
    r = go(pre, fcfg)
    assert r.evaluations == n_evaluations(SMALL) == 8 * 11
    assert len(r.best_so_far) == len(r.mean_f) == len(r.gbest_k) == len(r.sigma_mean) == 11
    assert np.all(np.diff(r.best_so_far) <= 1e-12)                      # elitism: best never gets worse
    assert r.f == pytest.approx(r.best_so_far[-1])
    assert r.f == pytest.approx(fitness_terms(pre.T, r.S, fcfg).f)


def test_same_seed_same_result_and_seed_matters(moons):
    _, _, pre, fcfg = moons
    a, b, c = go(pre, fcfg, seed=3), go(pre, fcfg, seed=3), go(pre, fcfg, seed=4)
    assert np.array_equal(a.S, b.S) and a.f == b.f and np.array_equal(a.best_so_far, b.best_so_far)
    assert not np.array_equal(a.best_so_far, c.best_so_far)


def test_sets_are_feasible(moons):
    _, _, pre, fcfg = moons
    r = go(pre, fcfg, EPConfig(mu=10, G=30, q=5), seed=1)
    m = pre.C.size
    assert fcfg.kmin <= r.k <= min(fcfg.kmax, m) and r.S.size == r.k
    assert np.unique(r.S).size == r.k and r.S.min() >= 0 and r.S.max() < m
    assert np.all(np.diff(r.S) > 0)                                      # sorted, distinct


def test_finds_the_two_moons(moons):
    _, y, pre, fcfg = moons
    r = go(pre, fcfg, EPConfig(), seed=0)
    _, lab = assign(pre.T, r.S)
    assert r.k == 2 and adjusted_rand_score(y, lab) > 0.95


def test_k_fixed_keeps_k(moons):
    _, _, pre, fcfg = moons
    r = go(pre, fcfg, EPConfig(mu=6, G=8, q=3, k_fixed=4), seed=0)
    assert r.k == 4 and set(r.gbest_k.tolist()) == {4}
    with pytest.raises(ValueError):
        go(pre, fcfg, EPConfig(mu=6, G=8, q=3, k_fixed=1000), seed=0)


def test_no_struct_never_changes_k():
    T = np.abs(np.subtract.outer(np.arange(20.0), np.arange(60.0) / 3.0)).astype(np.float32)
    fcfg = FitnessConfig(kmin=2, kmax=6, n_min=2)
    geo = pool_geometry(T, np.arange(20) * 3, np.ones(20))
    rng = np.random.default_rng(0)
    S, sizes = np.array([1, 7, 12]), np.array([10, 20, 30])
    for _ in range(200):
        child, _, kind = mutate(S, sizes, 2.0, geo, fcfg, EPConfig(structural=False), 0.3, 5.0, rng)
        assert kind == "move" and child.size == 3


def toy_geometry():
    # 6 pool points on a line at 0..5; densities favour point 5
    D = np.abs(np.subtract.outer(np.arange(6.0), np.arange(6.0)))
    return PoolGeometry(D, np.argsort(D, axis=1, kind="stable"), np.array([1, 1, 1, 1, 1, 50.0]))


def test_birth_prefers_dense_far_points_and_death_removes_smallest():
    geo = toy_geometry()
    fcfg = FitnessConfig(kmin=2, kmax=4, n_min=1)
    cfg = EPConfig(p_struct=1.0, self_adapt=False)
    rng = np.random.default_rng(1)
    births = []
    for _ in range(300):
        child, _, kind = mutate(np.array([0, 1]), np.array([5, 5]), 1.0, geo, fcfg, cfg, 0.3, 2.0, rng)
        if kind == "birth":
            births.append(int(np.setdiff1d(child, [0, 1])[0]))
    assert births and np.mean(np.array(births) == 5) > 0.8              # rho * delta is largest at point 5
    rng = np.random.default_rng(2)
    for _ in range(50):                                                  # k = kmax: only death is possible
        child, _, kind = mutate(np.array([0, 2, 3, 5]), np.array([9, 1, 7, 8]), 1.0, geo, fcfg, cfg, 0.3, 2.0, rng)
        if kind == "death":
            assert child.tolist() == [0, 3, 5]


def test_guided_move_is_local():
    geo = toy_geometry()
    fcfg = FitnessConfig(kmin=2, kmax=4, n_min=1)
    rng = np.random.default_rng(0)
    cfg = EPConfig(p_struct=0.0, self_adapt=False)
    jumps = []
    for _ in range(300):
        child, _, _ = mutate(np.array([0, 5]), np.array([3, 3]), 1.0, geo, fcfg, cfg, 0.3, 2.0, rng)
        old = {0, 5}
        new = set(child.tolist())
        moved_from = (old - new).pop()
        moved_to = (new - old).pop()
        jumps.append(abs(moved_to - moved_from))
    assert np.mean(np.array(jumps) == 1) > 0.6                           # sigma = 1: mostly the nearest neighbour


def test_tournament_keeps_the_best():
    rng = np.random.default_rng(0)
    for _ in range(50):
        F = rng.random(20)
        keep = tournament_survivors(F, 10, 4, rng)
        assert keep.size == 10 and np.unique(keep).size == 10 and int(np.argmin(F)) in keep


def test_tau_rule():
    assert tau_of(30) == pytest.approx(1 / np.sqrt(2 * np.sqrt(30)))


def test_reference_baselines_on_blobs():
    X, y = make_blobs(n_samples=200, centers=[[-5, 0], [5, 0], [0, 6]], random_state=0)
    Z = (X - X.mean(0)) / X.std(0)
    for r in (run_fasterpam_true_k(Z, 3, 0), run_dpc_true_k(Z, 3), run_spectral_true_k(Z, 3, 0)):
        assert r.k == 3 and r.labels.shape == (200,) and adjusted_rand_score(y, r.labels) > 0.95
    h = run_hdbscan(Z)
    assert h.k >= 1 and h.labels.shape == (200,)


def test_dpc_is_deterministic():
    X, _ = make_moons(n_samples=150, noise=0.05, random_state=1)
    a, b = run_dpc_true_k(X, 2), run_dpc_true_k(X, 2)
    assert np.array_equal(a.labels, b.labels)
