"""Tests of the gate's own machinery (experiments/gate.py): partition score, exhaustive search, bookkeeping."""
import itertools
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import gate  # noqa: E402

from dmep.fitness import FitnessConfig, assign, fitness_terms  # noqa: E402
from tests.ref_utils import ref_fitness, toy_table  # noqa: E402

TOY = FitnessConfig(kmin=2, kmax=3, n_min=2, lam=1.0, eps=1e-3)


def ref_partition_score(T, part, cfg):
    """Plain-Python version of the section 11 text."""
    N = T.shape[1]
    ids = sorted(set(part.tolist()))
    k = len(ids)
    med = {}
    for c in ids:
        members = [i for i in range(N) if part[i] == c]
        sums = [sum(float(T[j, i]) for i in members) for j in range(T.shape[0])]
        med[c] = min(range(T.shape[0]), key=lambda j: (sums[j], j))
    s_tot = 0.0
    for i in range(N):
        a = float(T[med[part[i]], i])
        b = min(float(T[med[c], i]) for c in ids if c != part[i])
        mx = max(a, b)
        s_tot += 0.0 if mx == 0 else (b - a) / mx
    sizes = [int(np.sum(part == c)) for c in ids]
    pen = sum(max(0.0, 1 - n / cfg.n_min) for n in sizes) / k
    return -s_tot / N + cfg.lam * pen + cfg.eps * k / cfg.kmax


def test_toy_true_partition_scores_like_its_optimum():
    r = gate.partition_score(toy_table(), np.array([0, 0, 0, 1, 1, 1]), TOY)
    assert r["medoids"] == [1, 3]                                   # c2 and c4 minimise the summed distance
    assert r["score"] == pytest.approx(-0.93267, abs=5e-6)
    assert r["score"] == pytest.approx(fitness_terms(toy_table(), [1, 3], TOY).f, abs=1e-12)


def test_toy_mixed_partition_scores_worse():
    good = gate.partition_score(toy_table(), np.array([0, 0, 0, 1, 1, 1]), TOY)["score"]
    mixed = gate.partition_score(toy_table(), np.array([0, 1, 0, 1, 0, 1]), TOY)["score"]
    assert mixed > good + 0.5


@pytest.mark.parametrize("seed", range(6))
def test_matches_plain_python_reference(seed):
    rng = np.random.default_rng(seed)
    T = (rng.random((15, 70)) * 4).astype(np.float32)
    cfg = FitnessConfig(kmin=2, kmax=9, n_min=5)
    for _ in range(10):
        k = int(rng.integers(2, 7))
        part = rng.integers(0, k, size=70)
        if len(set(part.tolist())) < 2:
            continue
        got = gate.partition_score(T, part, cfg)["score"]
        assert got == pytest.approx(ref_partition_score(T, part, cfg), abs=1e-12)


def test_label_values_do_not_matter():
    rng = np.random.default_rng(0)
    T = rng.random((10, 40)).astype(np.float32)
    part = rng.integers(0, 3, size=40)
    cfg = FitnessConfig.from_N(40)
    a = gate.partition_score(T, part, cfg)["score"]
    b = gate.partition_score(T, np.array([7, 3, 99])[part], cfg)["score"]
    assert a == pytest.approx(b, abs=1e-15)


def test_one_cluster_rejected():
    with pytest.raises(ValueError):
        gate.partition_score(toy_table(), np.zeros(6, dtype=int), TOY)


def test_equals_fitness_when_partition_is_voronoi_of_its_own_medoids():
    """Section 11: for P = P(S) with S made of P's own medoids, score(P) == f(S). Found by Voronoi iteration."""
    cfg = FitnessConfig(kmin=2, kmax=9, n_min=3)
    found = 0
    for seed in range(40):
        rng = np.random.default_rng(seed)
        T = (rng.random((15, 80)) * 3).astype(np.float32)
        S = sorted(rng.choice(15, size=int(rng.integers(2, 5)), replace=False).tolist())
        for _ in range(60):
            _, lab = assign(T, S)
            if len(set(lab.tolist())) < len(S):
                break
            S_new = sorted(gate.partition_score(T, lab, cfg)["medoids"])
            if S_new == S:
                r = gate.partition_score(T, lab, cfg)["score"]
                assert r == pytest.approx(fitness_terms(T, S, cfg).f, abs=1e-12)
                found += 1
                break
            S = S_new
    assert found >= 5


def test_exhaustive_matches_bruteforce_reference():
    rng = np.random.default_rng(3)
    T = (rng.random((7, 30)) * 3).astype(np.float32)
    cfg = FitnessConfig(kmin=2, kmax=6, n_min=3)
    best, count = gate.exhaustive(T, cfg)
    assert count == 21 + 35                                          # C(7,2) + C(7,3)
    for k in (2, 3):
        ref = min(ref_fitness(T, S, cfg.n_min, cfg.kmax)[0] for S in itertools.combinations(range(7), k))
        assert best[k][0] == pytest.approx(ref, abs=1e-12)
        assert fitness_terms(T, best[k][1], cfg).f == pytest.approx(best[k][0], abs=1e-12)


def test_parse_seeds():
    assert gate.parse_seeds("0-3,7") == [0, 1, 2, 3, 7]
    assert gate.parse_seeds("5") == [5]


def test_defaults_hash_changes_with_the_config(tmp_path):
    d1, h1 = gate.load_defaults()
    p = tmp_path / "d.yaml"
    p.write_text((ROOT / "experiments/configs/default.yaml").read_text().replace("K: 10", "K: 7"))
    d2, h2 = gate.load_defaults(p)
    assert d1["graph"]["K"] == 10 and d2["graph"]["K"] == 7 and h1 != h2
    assert gate.load_defaults()[1] == h1                               # stable


def test_summarise_requires_every_cell_to_pass():
    cells = [{"dataset": "moons", "data_seed": s, "stages": {"G0": {"pass": True}, "G1": {"pass": s != 2}}} for s in range(4)]
    v = gate.summarise(cells, ("G0", "G1", "G2"))
    assert v["G0"]["cells_passed"] == 4 and v["G1"]["cells_passed"] == 3 and v["G1"]["failed"] == ["moons_s2"]
    assert v["G2"]["cells_run"] == 0                                    # not run is not a pass


def test_run_cell_smoke_and_stage_merging(tmp_path):
    d, h = gate.load_defaults()
    c = gate.run_cell("moons", 0, ["G0"], d, h, tmp_path, git={"commit": "test", "dirty": False})
    g0 = c["stages"]["G0"]
    assert g0["pass"] and g0["n_components"] == 2 and g0["components_ari"] == pytest.approx(1.0)
    assert g0["min_pool_per_class"] >= 5
    c = gate.run_cell("moons", 0, ["G1"], d, h, tmp_path, n_random=15, git={"commit": "test", "dirty": False})
    assert set(c["stages"]) == {"G0", "G1"}                             # second run kept the first stage
    g1 = c["stages"]["G1"]
    assert g1["n_random"] == 15 and g1["pass"] and g1["margin_vs_kmeans_true_k"] >= 0.20
    on_disk = json.loads(gate.cell_path(tmp_path, "moons", 0).read_text())
    assert on_disk["stages"]["G0"]["meta"]["defaults_hash"] == h and on_disk["config"]["kmax"] == 23


def test_git_state_ignores_results_but_not_code(tmp_path, monkeypatch):
    """The gate's own output files must not make the record look UNCOMMITTED; a changed code file must."""
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "code.py").write_text("x = 1\n")
    git("add", "code.py")
    git("commit", "-qm", "base")
    monkeypatch.setattr(gate, "ROOT", tmp_path)
    assert gate.git_state()["dirty"] is False
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "cell.json").write_text("{}")
    assert gate.git_state()["dirty"] is False                          # untracked results do not count
    (tmp_path / "code.py").write_text("x = 2\n")
    assert gate.git_state()["dirty"] is True                           # modified code does
    (tmp_path / "code.py").write_text("x = 1\n")
    (tmp_path / "new_module.py").write_text("y = 1\n")
    assert gate.git_state()["dirty"] is True                           # so does a new untracked code file