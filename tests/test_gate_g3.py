"""Tests of stage G3 and the gate's bookkeeping added in Task 3 (experiments/gate.py)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.metrics import adjusted_rand_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import gate  # noqa: E402

from dmep.fitness import assign  # noqa: E402
from dmep.swarm import SwarmConfig, SwarmResult, n_evaluations  # noqa: E402

D, H = gate.load_defaults()
X, Y, PRE, CFG = gate.make_cell("moons", 0, D)
BEST, _ = gate.exhaustive(PRE.T, CFG, ks=(2,))
F_OPT2, S_OPT2 = BEST[2]
BAD_SET = np.arange(23, dtype=np.int64)                       # 23 clusters of 2 classes: poor ARI
SC_FAKE = SwarmConfig(P=2, Tmax=3)
CLEAN = {"commit": "test", "dirty": False}


def fake_search(kind_of_seed):
    """A stand-in for run_swarm / run_random_search whose outcome per seed is chosen by the test."""
    def run(T, fcfg, scfg, seed):
        kind = kind_of_seed(seed)
        S = BAD_SET if kind == "badari" else np.array(S_OPT2, dtype=np.int64)
        f = F_OPT2 + {"ok": 0.0, "badari": 0.0, "far": 0.5, "edge": 0.01, "over": 0.0100001, "below": -0.01}[kind]
        L = scfg.Tmax + 1
        return SwarmResult(S, f, S.size, np.full(L, f), np.full(L, f), np.full(L, S.size), n_evaluations(scfg), 0.0, {})
    return run


def g3(monkeypatch, swarm_kinds, n_runs=30, scfg=SC_FAKE, g2=None):
    monkeypatch.setattr(gate, "run_swarm", fake_search(lambda s: swarm_kinds[s]))
    monkeypatch.setattr(gate, "run_random_search", fake_search(lambda s: "ok"))
    return gate.stage_g3(Y, PRE, CFG, scfg, n_runs, g2)


def test_precondition_bad_set_really_has_poor_ari():
    _, lab = assign(PRE.T, BAD_SET)
    assert adjusted_rand_score(Y, lab) < 0.95
    _, lab = assign(PRE.T, np.array(S_OPT2))
    assert adjusted_rand_score(Y, lab) >= 0.95


@pytest.mark.parametrize("n_bad, kind, expect_pass", [(3, "far", True), (4, "far", False), (3, "badari", True), (4, "badari", False)])
def test_g3_needs_at_least_27_of_30_for_each_criterion(monkeypatch, n_bad, kind, expect_pass):
    r = g3(monkeypatch, [kind] * n_bad + ["ok"] * (30 - n_bad))
    assert r["pass"] is expect_pass and not r["inconsistent"]
    if kind == "far":
        assert r["swarm"]["n_within"] == 30 - n_bad and r["pass_1"] is expect_pass and r["pass_2"] is True
    else:
        assert r["swarm"]["n_ari"] == 30 - n_bad and r["pass_2"] is expect_pass and r["pass_1"] is True


def test_g3_tolerance_is_f_opt2_plus_0_01_inclusive(monkeypatch):
    # "edge" sits exactly at f_opt2 + 0.01 (counts), "over" is just beyond it (does not)
    r = g3(monkeypatch, ["edge"] * 30)
    assert r["swarm"]["n_within"] == 30
    r = g3(monkeypatch, ["over"] * 30)
    assert r["swarm"]["n_within"] == 0


def test_g3_logs_signed_gap_and_final_k_per_run(monkeypatch):
    r = g3(monkeypatch, ["far"] + ["ok"] * 29)
    runs = r["runs"]["swarm"]
    assert [x["seed"] for x in runs] == list(range(30))
    assert runs[0]["gap"] == pytest.approx(0.5) and runs[1]["gap"] == pytest.approx(0.0)
    assert all(x["k"] == 2 and x["evaluations"] == n_evaluations(SC_FAKE) for x in runs)
    assert r["swarm"]["final_k_counts"] == {"2": 30} and r["swarm"]["max_gap"] == pytest.approx(0.5)
    assert r["f_opt2"] == pytest.approx(F_OPT2) and r["budget_evaluations"] == n_evaluations(SC_FAKE)
    assert r["comparison"]["swarm_worse"] == 1 and r["comparison"]["equal"] == 29


def test_g3_stops_when_a_run_beats_the_exhaustive_optimum(monkeypatch):
    r = g3(monkeypatch, ["below"] + ["ok"] * 29)
    assert r["inconsistent"] and not r["pass"] and "below the exhaustive" in r["stop_reason"]


def test_g3_stops_on_a_stale_g2_cell(monkeypatch):
    assert not g3(monkeypatch, ["ok"] * 30, g2=F_OPT2)["inconsistent"]
    r = g3(monkeypatch, ["ok"] * 30, g2=F_OPT2 + 1e-6)
    assert r["inconsistent"] and not r["pass"] and "stale G2" in r["stop_reason"]


def test_g3_with_fewer_than_30_runs_can_never_pass(monkeypatch):
    r = g3(monkeypatch, ["ok"] * 5, n_runs=5)
    assert r["n_runs"] == 5 and r["swarm"]["n_within"] == 5 and r["pass"] is False


def test_g3_real_searches_smoke():
    sc = SwarmConfig(P=5, Tmax=4)
    r = gate.stage_g3(Y, PRE, CFG, sc, n_runs=2)
    assert r["f_opt2"] == pytest.approx(F_OPT2, abs=1e-12) and r["exhaustive_evaluations"] == 4950
    for method in ("swarm", "random"):
        for run in r["runs"][method]:
            assert run["evaluations"] == 25 == n_evaluations(sc)
            assert run["gap"] == pytest.approx(run["f"] - F_OPT2, abs=1e-12) and run["gap"] >= -1e-12
            _, lab = assign(PRE.T, np.array(run["S"]))
            assert run["ari"] == pytest.approx(adjusted_rand_score(Y, lab), abs=1e-12)
            assert len(run["best_so_far"]) == sc.Tmax + 1
    assert not r["inconsistent"] and r["swarm_config"] == sc.to_dict()


def test_run_cell_g3_only_on_data_seed_0(tmp_path):
    with pytest.raises(ValueError):
        gate.run_cell("moons", 1, ["G3"], D, H, tmp_path, git=CLEAN)


def test_main_skips_g3_for_other_data_seeds(tmp_path):
    assert gate.main(["--seeds", "1", "--datasets", "moons", "--stages", "G3", "--out", str(tmp_path)]) == 0
    assert not (tmp_path / "cells" / "moons_s1.json").exists()


def test_main_exits_2_when_g3_is_inconsistent(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(gate, "run_swarm", fake_search(lambda s: "below"))
    monkeypatch.setattr(gate, "run_random_search", fake_search(lambda s: "ok"))
    rc = gate.main(["--seeds", "0", "--datasets", "moons", "--stages", "G3", "--out", str(tmp_path)])
    assert rc == 2
    assert "STOPPED (inconsistent)" in (tmp_path / "gate_tier1_summary.md").read_text()
    assert "GATE STOPPED" in capsys.readouterr().out
    assert json.loads((tmp_path / "cells" / "moons_s0.json").read_text())["stages"]["G3"]["inconsistent"]


def test_require_clean_refuses_on_a_dirty_tree(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "git_state", lambda: {"commit": "abc", "dirty": True})
    assert gate.main(["--require-clean", "--seeds", "0", "--datasets", "moons", "--stages", "G0", "--out", str(tmp_path)]) == 3
    assert not (tmp_path / "cells").exists()
    assert gate.main(["--seeds", "0", "--datasets", "moons", "--stages", "G0", "--out", str(tmp_path)]) == 0   # warns only


# ---- bookkeeping ---------------------------------------------------------------------------------------------
def _g0_cell(dataset, seed, commit, dirty=False):
    return {"dataset": dataset, "data_seed": seed,
            "stages": {"G0": {"pass": True, "min_pool_per_class": 5, "n_components": 2, "components_ari": 1.0,
                              "meta": {"git": {"commit": commit, "dirty": dirty}, "defaults_hash": "h1"}}}}


def test_provenance_counts_commit_dirty_and_hash_per_stage():
    cells = [_g0_cell("moons", 0, "aaa"), _g0_cell("moons", 1, "aaa"), _g0_cell("circles", 0, "bbb", dirty=True)]
    p = gate.provenance(cells, ("G0", "G1"))
    assert p["G0"] == {("aaa", False, "h1"): 2, ("bbb", True, "h1"): 1} and p["G1"] == {}


def test_summary_flags_mixed_commits_and_dirty_trees(tmp_path):
    mixed = [_g0_cell("moons", 0, "aaa0000000"), _g0_cell("moons", 1, "bbb0000000")]
    text = gate.write_summary(tmp_path, mixed, ("G0",), "h1")
    assert "commit aaa0000000 clean" in text and "commit bbb0000000 clean" in text
    assert "across all stages: **NO**" in text
    text = gate.write_summary(tmp_path, [_g0_cell("moons", 0, "aaa0000000", dirty=True)], ("G0",), "h1")
    assert "UNCOMMITTED CHANGES, defaults h1" in text and "across all stages: **NO**" in text
    text = gate.write_summary(tmp_path, [_g0_cell("moons", 0, "aaa0000000"), _g0_cell("moons", 1, "aaa0000000")], ("G0",), "h1")
    assert "across all stages: **YES**" in text


def test_summary_marks_missing_cells_incomplete(tmp_path):
    cells = [_g0_cell("moons", 0, "aaa0000000")]
    assert "**G0: INCOMPLETE**  (1/1 cells of 20 expected)" in gate.write_summary(tmp_path, cells, ("G0",), "h1", {"G0": 20})
    assert "**G0: PASS**  (1/1 cells of 1 expected)" in gate.write_summary(tmp_path, cells, ("G0",), "h1", {"G0": 1})