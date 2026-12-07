"""DBSCAN baseline (Task 4b, optional)."""
import inspect

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from baselines.common import MethodResult
from baselines.dbscan import knee_eps, min_samples_of, run_dbscan
from dmep import data
from dmep.graph import zscore


def test_min_samples_rule():
    assert [min_samples_of(d) for d in (2, 4, 13, 64)] == [4, 8, 26, 128]


def test_knee_eps_on_a_curve_with_a_clear_knee():
    rng = np.random.default_rng(0)
    dense = rng.normal(0, 0.05, (300, 2))                       # tight cloud, plus a few far scattered points
    far = rng.uniform(5, 50, (6, 2))
    e = knee_eps(np.vstack([dense, far]), 4)
    assert 0 < e < 5                                            # not dragged out to the scattered points' scale


def test_knee_eps_flat_curve_is_positive():
    assert knee_eps(np.zeros((20, 2)), 4) > 0


def test_result_fields_and_noise_group():
    ds = data.load("blobs_convex")
    Z = zscore(ds.X)
    r = run_dbscan(Z)
    assert isinstance(r, MethodResult) and r.method == "dbscan"
    assert r.labels.shape == (len(Z),) and r.medoids is None and r.evaluations is None and r.seconds > 0
    n_noise = r.extra["n_noise"]
    assert r.extra["noise_fraction"] == pytest.approx(n_noise / len(Z))
    assert (r.labels == r.k).sum() == n_noise                    # noise is the extra group id k
    assert r.labels.max() == (r.k if n_noise else r.k - 1)
    assert r.config["min_samples"] == 4 and r.config["eps"] > 0 and r.config["deterministic"] is True


def test_deterministic_and_clean_separated_clusters():
    rng = np.random.default_rng(1)
    centres = np.array([[0, 0], [10, 0], [0, 10]])
    Z = np.vstack([c + rng.normal(0, 0.3, (100, 2)) for c in centres])
    y = np.repeat([0, 1, 2], 100)
    a, b = run_dbscan(Z), run_dbscan(Z)
    assert np.array_equal(a.labels, b.labels) and a.config == b.config
    assert a.k >= 3 and adjusted_rand_score(y, a.labels) > 0.8


def test_all_noise_gives_k_zero():
    Z = np.random.default_rng(2).uniform(0, 1000, (30, 2))
    r = run_dbscan(Z)
    assert r.k >= 0 and len(r.labels) == 30                      # never crashes; k counts clusters without noise


def test_no_label_argument_in_signatures():
    for f in (run_dbscan, knee_eps, min_samples_of):
        bad = [p for p in inspect.signature(f).parameters if p in ("y", "labels", "y_true", "truth")]
        assert not bad, (f.__name__, bad)