"""experiments/diagnostics.py (DESIGN.md C17, C19): dataset definitions, coverage, convex control, output."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import diagnostics as dg  # noqa: E402
import gate  # noqa: E402

from dmep.swarm import SwarmConfig  # noqa: E402

D, H = gate.load_defaults()


def test_varied_variants_have_the_declared_sizes():
    assert np.bincount(dg.make_varied("hard", 0)[1]).tolist() == [225, 225, 50]
    assert np.bincount(dg.make_varied("mild", 0)[1]).tolist() == [200, 200, 100]


def test_convex_control_dataset():
    X, y = dg.make_convex(0)
    assert X.shape == (500, 2) and np.bincount(y).tolist() == sorted(np.bincount(y).tolist(), reverse=True) or len(set(y)) == 3
    assert len(set(y.tolist())) == 3


def test_pool_coverage_rows_are_consistent():
    rows = dg.pool_coverage([0], D)
    assert [r["variant"] for r in rows] == ["hard", "mild"]
    for r in rows:
        assert r["sparse_in_pool"] == r["pool_per_class"][dg.SPARSE_LABEL]
        assert r["flag"] is (r["sparse_in_pool"] < 5) and sum(r["pool_per_class"].values()) == r["pool_size"]


def test_convex_control_rows_are_consistent():
    rows = dg.convex_control([0], 2, D, scfg=SwarmConfig(P=5, Tmax=4))
    r = rows[0]
    assert len(r["sdps_ari"]) == len(r["kmeans_true_k_ari"]) == len(r["sdps_k"]) == 2
    assert r["sdps_median_ari"] == pytest.approx(np.median(r["sdps_ari"]))
    assert r["difference"] == pytest.approx(r["sdps_median_ari"] - r["kmeans_true_k_median_ari"])
    assert r["flag"] is (r["sdps_median_ari"] < r["kmeans_true_k_median_ari"] - 0.05)


def test_main_writes_records_with_provenance(tmp_path):
    assert dg.main(["--which", "coverage", "--seeds", "0", "--out", str(tmp_path)]) == 0
    d = json.loads((tmp_path / "coverage.json").read_text())
    assert d["kind"] == "coverage" and d["meta"]["git"]["commit"] and "dirty" in d["meta"]["git"] and len(d["rows"]) == 2
    assert "Pool coverage" in (tmp_path / "diagnostics_summary.md").read_text()


def test_require_clean_refuses_on_a_dirty_tree(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "git_state", lambda: {"commit": "abc", "dirty": True})
    assert dg.main(["--require-clean", "--which", "coverage", "--seeds", "0", "--out", str(tmp_path)]) == 3
    assert not (tmp_path / "coverage.json").exists()