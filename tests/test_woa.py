"""WOA-kMedoids baseline (Task 4b, C20)."""
import inspect

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from baselines.common import MethodResult
from baselines.woa_kmedoids import (decode_position, run_woa_k, run_woa_ksel, run_woa_true_k, sum_dist_fitness,
                                    whale_step)
from dmep import data
from dmep.graph import zscore


@pytest.fixture(scope="module")
def blobs():
    ds = data.load("blobs_convex")
    return zscore(ds.X), ds.y


def test_decode_rounds_clips_and_repairs_duplicates():
    rng = np.random.default_rng(0)
    assert decode_position(np.array([2.4, 7.6, -3.0, 99.0]), 10, rng).tolist() == [2, 8, 0, 9]
    d = decode_position(np.array([3.1, 2.9, 3.0, 5.0]), 10, rng)         # 3, 3, 3, 5 -> two repaired
    assert len(set(d.tolist())) == 4 and d.min() >= 0 and d.max() <= 9 and 3 in d and 5 in d


def test_fitness_matches_brute_force_and_min_cluster_rule(blobs):
    Z, _ = blobs
    zz = (Z * Z).sum(axis=1)
    med = np.array([0, 100, 200])
    f, a = sum_dist_fitness(Z, zz, med)
    brute = sum(np.linalg.norm(z - Z[med], axis=1).min() for z in Z)
    assert f == pytest.approx(brute, rel=1e-9)
    # a medoid placed on an outlier-like far point gives a singleton cluster -> +inf
    Z2 = np.vstack([Z[:50], [[100.0, 100.0]]])
    f2, _ = sum_dist_fitness(Z2, (Z2 * Z2).sum(axis=1), np.array([0, 50]))
    assert f2 == np.inf


def test_whale_step_stays_in_bounds_and_is_synchronous():
    rng = np.random.default_rng(1)
    X = rng.uniform(0, 49, (6, 3)); prey = X[0].copy(); before = X.copy()
    U = rng.random((6, 5))
    out = whale_step(X, prey, 1.5, U, 50)
    assert out.shape == X.shape and out.min() >= 0 and out.max() <= 49
    assert np.array_equal(X, before)                                     # input not modified in place


def test_exact_budget_fields_and_monotone_curve(blobs):
    Z, _ = blobs
    r = run_woa_k(Z, 3, seed=1, P=8, Tmax=10)
    assert isinstance(r, MethodResult) and r.evaluations == 8 * 11
    assert r.best_so_far.shape == (11,) and np.all(np.diff(r.best_so_far) <= 1e-12)
    assert len(r.medoids) == 3 and len(set(r.medoids.tolist())) == 3 and r.medoids.max() < len(Z)
    assert r.labels.shape == (len(Z),) and r.labels.max() < 3
    assert r.extra["f"] == pytest.approx(r.best_so_far[-1])


def test_same_seed_same_result(blobs):
    Z, _ = blobs
    a, b, c = (run_woa_k(Z, 3, s, P=8, Tmax=10) for s in (4, 4, 5))
    assert np.array_equal(a.medoids, b.medoids) and np.array_equal(a.labels, b.labels)
    assert not np.array_equal(a.best_so_far, c.best_so_far)


def test_default_budget_is_3030_and_finds_convex_blobs(blobs):
    Z, y = blobs
    r = run_woa_true_k(Z, 3, seed=0)
    assert r.method == "woa_true_k" and r.evaluations == 3030 and r.config["P"] == 30
    assert adjusted_rand_score(y, r.labels) > 0.95


def test_ksel_picks_three_by_silhouette_and_counts_budget(blobs):
    Z, y = blobs
    r = run_woa_ksel(Z, kmax=5, seed=0, P=12, Tmax=30)
    assert r.method == "woa_ksel" and r.k == 3 and set(r.extra["silhouette_by_k"]) == {2, 3, 4, 5}
    assert r.evaluations == 4 * 12 * 31 and adjusted_rand_score(y, r.labels) > 0.95


def test_bad_k_rejected(blobs):
    with pytest.raises(ValueError):
        run_woa_k(blobs[0], 1, 0)


def test_no_label_argument_in_signatures():
    for f in (run_woa_k, run_woa_true_k, run_woa_ksel, decode_position, sum_dist_fitness, whale_step):
        bad = [p for p in inspect.signature(f).parameters if p in ("y", "labels", "y_true", "truth")]
        assert not bad, (f.__name__, bad)