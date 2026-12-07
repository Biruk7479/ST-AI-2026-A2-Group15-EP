"""The DynMSC baseline added after the main run (experiments/dynmsc_baseline.py)."""
import inspect
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import sparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

import dynmsc_baseline as dyn  # noqa: E402
from dmep import data  # noqa: E402
from dmep.pool import precompute  # noqa: E402


@pytest.fixture(scope="module")
def moons():
    ds = data.load("moons")
    return ds, precompute(ds.X, K=10, p=2.0, m=None, drop_pct=15.0)


def test_geodesic_matrix_is_a_metric_table():
    # path 0-1-2 plus an isolated point 3: d(0,2) = 1 + 4, point 3 unreachable -> 2 x max finite
    G = sparse.csr_matrix(np.array([[0, 1, 0, 0], [1, 0, 4, 0], [0, 4, 0, 0], [0, 0, 0, 0]], dtype=float))
    D, lam = dyn.geodesic_matrix(G)
    assert D.dtype == np.float32 and D.shape == (4, 4)
    assert np.allclose(D, D.T) and np.all(np.diag(D) == 0)
    assert D[0, 2] == pytest.approx(5.0)
    assert lam == pytest.approx(10.0) and D[0, 3] == pytest.approx(10.0)


def test_geodesic_matrix_matches_the_pool_table(moons):
    _, pre = moons
    D, lam = dyn.geodesic_matrix(pre.G)
    A, fin = D[pre.C], pre.T < pre.Lam
    assert np.allclose(A[fin], pre.T[fin], rtol=1e-5, atol=1e-5)    # same finite distances as DM-EP's table T
    assert np.all(A[~fin] == np.float32(lam)) and lam >= pre.Lam    # unreachable: same rule, max over all pairs


@pytest.mark.parametrize("method", dyn.METHODS)
def test_run_dynmsc_returns_a_valid_partition(moons, method):
    ds, pre = moons
    D, info = dyn.distance_matrix(method, pre)
    res = dyn.run_dynmsc(method, D, 8, seed=3, matrix_seconds=0.0, info=info)
    assert res.labels.shape == (ds.n,) and 2 <= res.k <= 8
    assert np.unique(res.labels).size == res.k
    assert res.medoids.size == res.k and np.all(res.labels[res.medoids] == np.arange(res.k))
    again = dyn.run_dynmsc(method, D, 8, seed=3, matrix_seconds=0.0, info=info)
    assert np.array_equal(res.labels, again.labels)                 # seeded: reproducible


def test_no_labels_reach_the_baseline():
    src = inspect.getsource(dyn.run_dynmsc) + inspect.getsource(dyn.distance_matrix)
    assert ".y" not in src and "k_true" not in src
