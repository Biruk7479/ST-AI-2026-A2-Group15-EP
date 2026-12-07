import numpy as np
import pytest

from dmep.graph import build_graph, components, zscore
from dmep.pool import allowed_set, farthest_first_pool, pool_size, precompute
from tests.ref_utils import ref_geodesic, ref_graph, ref_pool


def _data(seed=0, n=80, d=3):
    return np.random.default_rng(seed).normal(size=(n, d))


@pytest.mark.parametrize("N,expected", [(50, 50), (100, 100), (500, 100), (10_000, 400), (100_000, 512), (581_012, 512)])
def test_pool_size_formula(N, expected):
    assert pool_size(N) == expected


def test_allowed_set_drops_bottom_15pct():
    rho = np.random.default_rng(0).uniform(1, 2, 500)
    A = allowed_set(rho)
    dropped = np.setdiff1d(np.arange(500), A)
    assert abs(len(dropped) - 75) <= 1
    assert rho[dropped].max() < rho[A].min()


def test_first_pool_point_is_densest_allowed():
    pre = precompute(_data(1), K=6)
    assert pre.C[0] == pre.allowed[np.argmax(pre.rho[pre.allowed])]


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_pool_matches_slow_reference(seed):
    X = _data(seed, n=70)
    pre = precompute(X, K=6, m=25)
    Z = zscore(X)
    W, kd = ref_graph(Z, 6, 2.0)
    Dg = ref_geodesic(W)
    rho = 1.0 / (kd.mean(axis=1) + 1e-12)
    assert np.array_equal(pre.C, ref_pool(Dg, rho, 25))


def test_table_matches_floyd_warshall():
    X = _data(3, n=60)
    pre = precompute(X, K=6, m=20)
    W, _ = ref_graph(zscore(X), 6, 2.0)
    Dg = ref_geodesic(W)
    assert np.isfinite(Dg).all()                       # connected for this seed
    assert np.allclose(pre.T, Dg[pre.C], rtol=1e-5)
    assert pre.Lam == pytest.approx(2.0 * Dg[pre.C].max(), rel=1e-12)


def test_table_layout():
    pre = precompute(_data(4, n=90), K=6, m=30)
    T = pre.T
    assert T.shape == (30, 90) and T.dtype == np.float32 and T.flags["C_CONTIGUOUS"]
    assert np.all(T[np.arange(30), pre.C] == 0)        # distance from a pool point to itself
    assert np.isfinite(T).all() and T.max() <= pre.Lam * (1 + 1e-6)


def test_deterministic():
    X = _data(5, n=100)
    a, b = precompute(X, K=8), precompute(X, K=8)
    assert np.array_equal(a.C, b.C) and np.array_equal(a.T, b.T) and a.Lam == b.Lam


def test_pool_inside_allowed_and_distinct():
    pre = precompute(_data(6, n=150), K=8)
    assert len(set(pre.C.tolist())) == len(pre.C)
    assert np.isin(pre.C, pre.allowed).all()


def test_m_eff_when_allowed_smaller_than_m():
    pre = precompute(_data(7, n=60), K=5)              # pool_size(60)=60, |A|~51
    assert len(pre.C) == len(pre.allowed) < 60


def test_disconnected_every_component_gets_pool_point():
    rng = np.random.default_rng(8)
    X = np.vstack([rng.normal(0, 1, (40, 2)), rng.normal(100, 1, (40, 2))])
    pre = precompute(X, K=5, m=5)
    n, lab = components(pre.G)
    assert n == 2
    assert set(lab[pre.C]) == {0, 1}                   # not both from the first blob
    cross = lab[pre.C][:, None] != lab[None, :]
    assert np.all(pre.T[cross] == np.float32(pre.Lam))
    finite_max = pre.T[~cross].max()
    assert pre.Lam == pytest.approx(2.0 * finite_max, rel=1e-5)


def test_duplicates_never_repeat_pool_points():
    X = np.vstack([np.zeros((30, 3)), _data(9, 70)])
    pre = precompute(X, K=10)
    assert len(set(pre.C.tolist())) == len(pre.C)
    assert np.isfinite(pre.T).all() and pre.Lam > 0