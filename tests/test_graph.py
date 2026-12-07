import numpy as np
import pytest

from dmep.graph import build_graph, components, knn, zscore
from tests.ref_utils import ref_graph


def _data(seed=0, n=80, d=3):
    return np.random.default_rng(seed).normal(size=(n, d))


def test_zscore_moments():
    Z = zscore(_data() * 7 + 3)
    assert np.allclose(Z.mean(axis=0), 0, atol=1e-12)
    assert np.allclose(Z.std(axis=0), 1, atol=1e-12)


def test_zscore_constant_feature():
    X = _data()
    X[:, 1] = 5.0
    Z = zscore(X)
    assert np.isfinite(Z).all() and np.all(Z[:, 1] == 0)


def test_knn_excludes_self_random():
    Z = zscore(_data())
    dist, idx = knn(Z, 10)
    assert dist.shape == idx.shape == (80, 10)
    assert not (idx == np.arange(80)[:, None]).any()
    assert (np.diff(dist, axis=1) >= -1e-15).all()
    assert all(len(set(r)) == 10 for r in idx)


def test_knn_excludes_self_with_many_duplicates():
    # 30 identical points, more than K=10: self is not always column 0 here
    X = np.vstack([np.zeros((30, 3)), _data(1, 70)])
    Z = zscore(X)
    dist, idx = knn(Z, 10)
    assert not (idx == np.arange(100)[:, None]).any()
    assert all(len(set(r)) == 10 for r in idx)
    assert np.all(dist[:30] == 0)                      # a duplicate's neighbours are duplicates


def test_graph_matches_bruteforce_weights():
    Z = zscore(_data(2))
    G, _ = build_graph(Z, K=7, p=2.0)
    W, _ = ref_graph(Z, 7, 2.0)
    assert np.allclose(G.toarray(), W, rtol=1e-12, atol=0)


def test_graph_symmetric_positive_sparse():
    Z = zscore(_data(3, n=200))
    K = 10
    G, _ = build_graph(Z, K=K, p=2.0)
    assert (G != G.T).nnz == 0
    assert G.data.min() > 0
    assert K * 200 <= G.nnz <= 2 * K * 200            # never dense: at most 2NK entries


def test_edge_floor_for_duplicates():
    X = np.vstack([np.zeros((15, 2)), _data(4, 40, 2)])
    G, _ = build_graph(zscore(X), K=5, p=2.0)
    assert G.data.min() == pytest.approx(1e-12)       # zero-weight edges kept as 1e-12, not dropped
    assert np.sum(G.data == 1e-12) > 0


def test_density_matches_reference():
    Z = zscore(_data(5))
    _, rho = build_graph(Z, K=8, p=2.0)
    _, kd = ref_graph(Z, 8, 2.0)
    assert np.allclose(rho, 1.0 / (kd.mean(axis=1) + 1e-12), rtol=1e-12)


def test_components_two_far_blobs():
    rng = np.random.default_rng(6)
    X = np.vstack([rng.normal(0, 1, (40, 2)), rng.normal(100, 1, (40, 2))])
    G, _ = build_graph(zscore(X), K=5, p=2.0)
    n, lab = components(G)
    assert n == 2
    assert len(set(lab[:40])) == 1 and len(set(lab[40:])) == 1 and lab[0] != lab[40]


def test_p_is_a_pure_exponent():
    Z = zscore(_data(7))
    G1, _ = build_graph(Z, K=6, p=1.0)
    G3, _ = build_graph(Z, K=6, p=3.0)
    assert np.allclose(G1.toarray() ** 3, G3.toarray(), rtol=1e-10)