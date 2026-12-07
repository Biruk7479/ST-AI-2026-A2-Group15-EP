"""K-Means++ baselines (Task 4b)."""
import inspect

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from baselines.common import MethodResult
from baselines.kmeanspp import run_kmeanspp_ksel, run_kmeanspp_true_k
from dmep import data
from dmep.graph import zscore


@pytest.fixture(scope="module")
def blobs():
    ds = data.load("blobs_convex")
    return zscore(ds.X), ds.y


def test_true_k_result_fields(blobs):
    Z, y = blobs
    r = run_kmeanspp_true_k(Z, 3, seed=0)
    assert isinstance(r, MethodResult) and r.method == "kmeanspp_true_k"
    assert r.labels.shape == (len(Z),) and r.k == 3 and len(np.unique(r.labels)) == 3
    assert r.medoids is None and r.seconds > 0
    assert adjusted_rand_score(y, r.labels) > 0.99


def test_ksel_picks_three_on_convex_blobs_and_logs_silhouettes(blobs):
    Z, y = blobs
    r = run_kmeanspp_ksel(Z, kmax=8, seed=0)
    assert r.k == 3 and set(r.extra["silhouette_by_k"]) == set(range(2, 9))
    assert r.k == max(r.extra["silhouette_by_k"], key=lambda k: (r.extra["silhouette_by_k"][k], -k))
    assert len(np.unique(r.labels)) == r.k and adjusted_rand_score(y, r.labels) > 0.99


def test_same_seed_same_result_and_config_is_logged(blobs):
    Z, _ = blobs
    a, b = run_kmeanspp_ksel(Z, 6, seed=3), run_kmeanspp_ksel(Z, 6, seed=3)
    assert np.array_equal(a.labels, b.labels) and a.k == b.k
    assert a.config == {"kmin": 2, "kmax": 6, "n_init": 10, "seed": 3}


def test_k_range_is_respected(blobs):
    Z, _ = blobs
    r = run_kmeanspp_ksel(Z, kmax=4, seed=1)
    assert 2 <= r.k <= 4 and max(r.extra["silhouette_by_k"]) == 4


def test_no_label_argument_in_any_baseline_signature():
    for f in (run_kmeanspp_true_k, run_kmeanspp_ksel):
        bad = [p for p in inspect.signature(f).parameters if p in ("y", "labels", "y_true", "truth")]
        assert not bad, (f.__name__, bad)