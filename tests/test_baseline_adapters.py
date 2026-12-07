"""SDPS / random-search adapters and the connected-components diagnostic (Task 4b)."""
import inspect
from dataclasses import replace

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

from baselines.adapters import run_random, run_sdps
from baselines.cc_diagnostic import run_components
from baselines.common import MethodResult
from dmep import data
from dmep.fitness import FitnessConfig
from dmep.pool import precompute
from dmep.swarm import SwarmConfig, n_evaluations

SCFG = SwarmConfig(P=8, Tmax=10)


def _prep(name):
    ds = data.load(name)
    pre = precompute(ds.X, K=10, p=2.0, m=None, drop_pct=15.0)
    cfg = replace(FitnessConfig.from_N(ds.n), kmin=2, lam=1.0, eps=1e-3)
    return ds, pre, cfg


@pytest.fixture(scope="module")
def moons():
    return _prep("moons")


@pytest.mark.parametrize("fn,name", [(run_sdps, "sdps"), (run_random, "random_search")])
def test_adapter_fields(moons, fn, name):
    ds, pre, cfg = moons
    r = fn(pre, cfg, SCFG, seed=1)
    assert isinstance(r, MethodResult) and r.method == name
    assert r.labels.shape == (ds.n,) and r.labels.min() >= 0 and r.labels.max() < r.k
    assert len(r.medoids) == r.k and len(set(r.medoids.tolist())) == r.k and r.medoids.max() < ds.n
    assert r.evaluations == n_evaluations(SCFG) == 8 * 11
    assert r.best_so_far.shape == (SCFG.Tmax + 1,) and np.all(np.diff(r.best_so_far) <= 1e-12)
    assert r.config["seed"] == 1 and r.config["P"] == 8 and r.seconds > 0
    assert r.extra["f"] == pytest.approx(r.best_so_far[-1])


def test_same_seed_same_labels_different_seed_differs(moons):
    _, pre, cfg = moons
    a, b, c = run_sdps(pre, cfg, SCFG, 2), run_sdps(pre, cfg, SCFG, 2), run_sdps(pre, cfg, SCFG, 3)
    assert np.array_equal(a.labels, b.labels) and np.array_equal(a.medoids, b.medoids)
    assert not np.array_equal(a.medoids, c.medoids)


@pytest.mark.parametrize("name,k,ari", [("moons", 2, 1.0), ("circles", 2, 1.0), ("blobs_convex", 3, 1.0),
                                        ("spirals", 1, 0.0), ("iris", 1, 0.0)])
def test_components_diagnostic(name, k, ari):
    ds, pre, _ = _prep(name)
    r = run_components(pre.G)
    assert r.method == "cc_diagnostic" and r.k == k and len(np.unique(r.labels)) == k
    assert adjusted_rand_score(ds.y, r.labels) == pytest.approx(ari)
    assert r.medoids is None and r.evaluations is None


def test_no_label_argument_in_signatures():
    for f in (run_sdps, run_random, run_components):
        bad = [p for p in inspect.signature(f).parameters if p in ("y", "labels", "y_true", "truth")]
        assert not bad, (f.__name__, bad)