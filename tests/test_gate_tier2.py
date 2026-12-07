"""Tier 2 additions to experiments/gate.py (DESIGN.md C17-C19)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.datasets import make_circles, make_moons

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import gate  # noqa: E402

from dmep.swarm import SwarmConfig, SwarmResult, n_evaluations  # noqa: E402

D, H = gate.load_defaults()
X, Y, PRE, CFG = gate.make_cell("moons", 0, D)
BEST, _ = gate.exhaustive(PRE.T, CFG, ks=(2, 3))          # real, computed once (about 10-20 s)
F2, F3 = BEST[2][0], BEST[3][0]
SC = SwarmConfig(P=2, Tmax=3)


def fake(kf):
    def run(T, fcfg, scfg, seed):
        k, f = kf(seed)
        S = np.arange(k, dtype=np.int64)
        L = scfg.Tmax + 1
        return SwarmResult(S, f, k, np.full(L, f), np.full(L, f), np.full(L, k), n_evaluations(scfg), 0.0, {})
    return run


@pytest.fixture
def g3(monkeypatch):
    monkeypatch.setattr(gate, "exhaustive", lambda T, cfg, ks=gate.G2_KS: ({k: BEST[k] for k in ks}, 0))

    def go(swarm_kf, tier=2, g2=None, g2k3=None, random_kf=lambda s: (2, F2)):
        monkeypatch.setattr(gate, "run_swarm", fake(swarm_kf))
        monkeypatch.setattr(gate, "run_random_search", fake(random_kf))
        return gate.stage_g3(Y, PRE, CFG, SC, 30, g2, tier, g2k3)
    return go


def test_tier2_datasets_follow_c17():
    X2, y2, _, _ = gate.make_cell("circles", 0, D, tier=2)
    Xr, yr = make_circles(n_samples=500, factor=0.5, noise=0.08, random_state=0)
    assert np.array_equal(X2, Xr) and np.array_equal(y2, yr)
    Xm, _, _, _ = gate.make_cell("moons", 0, D, tier=2)
    assert np.array_equal(Xm, make_moons(n_samples=500, noise=0.15, random_state=0)[0]) and not np.array_equal(Xm, X)
    assert gate.DEFAULT_OUT_T2.name == "tier2" and gate.DEFAULT_OUT.name == "tier1"


def test_tier2_run_below_k2_optimum_at_large_k_is_reported_not_stopped(g3):
    r = g3(lambda s: (10, F2 - 0.0275))
    assert not r["inconsistent"] and r["g21_certified"] is False
    assert r["n_below_k2"] == {"swarm": 30, "random": 0} and r["below_k2_ks"]["swarm"] == [10]
    assert r["f_opt3"] == pytest.approx(F3)


def test_tier1_rule_still_stops_the_same_run(g3):
    r = g3(lambda s: (10, F2 - 0.0275), tier=1)
    assert r["inconsistent"] and "below the exhaustive" in r["stop_reason"] and r["f_opt3"] is None


@pytest.mark.parametrize("k, f", [(2, F2 - 0.01), (3, F3 - 0.01)])
def test_tier2_stops_on_a_run_below_the_optimum_of_its_own_size(g3, k, f):
    r = g3(lambda s: (k, f))
    assert r["inconsistent"] and not r["pass"] and "below the exhaustive" in r["stop_reason"]


def test_tier2_k3_run_between_the_optima_is_fine(g3):
    r = g3(lambda s: (3, F3 + 0.001))
    assert not r["inconsistent"] and r["g21_certified"] is True and r["n_below_k2"] == {"swarm": 0, "random": 0}


def test_tier2_stale_g2_k3_cell_stops(g3):
    assert not g3(lambda s: (2, F2), g2=F2, g2k3=F3)["inconsistent"]
    r = g3(lambda s: (2, F2), g2=F2, g2k3=F3 + 1e-6)
    assert r["inconsistent"] and "stale G2" in r["stop_reason"]


def _cells(r):
    meta = {"git": {"commit": "abc0000000", "dirty": False}, "defaults_hash": "h1"}
    return [{"dataset": "moons", "data_seed": 0, "stages": {"G3": {**r, "meta": meta}}}]


def test_tier2_summary_says_not_certified(g3, tmp_path):
    text = gate.write_summary(tmp_path, _cells(g3(lambda s: (10, F2 - 0.0275))), ("G3",), "h1", None, tier=2)
    assert "not certified (G2.1)" in text and "NOT CERTIFIED" in text
    assert "criteria met" not in text and "PASS" not in text and "FAIL" not in text
    assert (tmp_path / "gate_tier2_summary.md").exists() and (tmp_path / "gate_tier2_cells.csv").exists()


def test_tier2_summary_says_criteria_met_when_certified(g3, tmp_path):
    text = gate.write_summary(tmp_path, _cells(g3(lambda s: (2, F2))), ("G3",), "h1", None, tier=2)
    assert "**G3: criteria met**" in text and "G2.1 (global minimum has k=2) certified" in text and "PASS" not in text


def test_main_tier2_uses_its_own_cells_and_labels(tmp_path):
    rc = gate.main(["--tier", "2", "--seeds", "0", "--datasets", "moons", "--stages", "G0", "--out", str(tmp_path)])
    assert rc == 0
    assert json.loads((tmp_path / "cells" / "moons_s0.json").read_text())["tier"] == 2
    assert "Tier 2" in (tmp_path / "gate_tier2_summary.md").read_text()