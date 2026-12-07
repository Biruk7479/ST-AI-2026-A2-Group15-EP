"""Task 5b: analysis/make_results.py on synthetic run records (no real runs needed)."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import wilcoxon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "experiments"))
import make_results as M                                            # noqa: E402
import run_all                                                      # noqa: E402

META = {"git": {"commit": "abcdef0123456789", "dirty": False}, "code_tree": "tree1", "defaults_hash": "h1",
        "sklearn": "1.7.2", "numpy": "2.2.6", "python": "3.10.12"}


def rec(dataset, method, seed, ari, k=2, f_last=None, n=100, k_true=2):
    r = {"dataset": dataset, "method": method, "seed": seed, "n": n, "d": 2, "k_true": k_true, "k": k, "ari": ari,
         "nmi": ari / 2, "seconds": 1.0, "meta": META, "best_so_far": None}
    if f_last is not None:
        r["best_so_far"] = [f_last + 1.0, f_last + 0.5, f_last]
    return r


def write(runs, records):
    for r in records:
        p = runs / r["dataset"] / (f"{r['method']}_det.json" if r["seed"] is None else f"{r['method']}_s{r['seed']}.json")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(r))


def full(dataset, rng, sdps_shift=0.2, n=100):
    out = []
    for m in M.STOCHASTIC:
        for s in M.SEEDS:
            base = rng.normal(0.5, 0.05)
            ari = base + (sdps_shift if m == "sdps" else 0.0)
            f = -0.8 if m == "sdps" else -0.7
            out.append(rec(dataset, m, s, ari, f_last=f + rng.normal(0, 0.01), n=n))
    out += [rec(dataset, "dbscan", None, 0.4, k=5, n=n), rec(dataset, "cc_diagnostic", None, 0.0, k=1, n=n)]
    return out


def test_method_lists_match_the_runner():
    assert set(M.STOCHASTIC) <= set(run_all.STOCHASTIC) and set(M.DETERMINISTIC) <= set(run_all.DETERMINISTIC)


def test_holm_known_example():
    assert M.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert M.holm([0.5]) == [0.5]
    assert all(0 <= x <= 1 for x in M.holm([0.9, 0.8, 0.99]))


def test_paired_wilcoxon_matches_scipy_and_effect_sign():
    rng = np.random.default_rng(0)
    a = rng.normal(1.0, 0.2, 30)
    b = rng.normal(0.8, 0.2, 30)
    t = M.paired_wilcoxon(a, b)
    ref = wilcoxon(a, b, alternative="two-sided")
    assert t["p"] == pytest.approx(ref.pvalue) and t["W"] == pytest.approx(ref.statistic)
    assert t["rank_biserial"] > 0 and t["median_diff"] == pytest.approx(np.median(a - b))
    assert M.paired_wilcoxon(b, a)["rank_biserial"] == pytest.approx(-t["rank_biserial"])


def test_wilcoxon_all_differences_zero_is_handled():
    t = M.paired_wilcoxon(np.ones(30), np.ones(30))
    assert t["p"] == 1.0 and t["rank_biserial"] == 0.0 and t["note"] == "all differences zero" and t["n_nonzero"] == 0


def test_describe():
    d = M.describe(list(range(1, 6)))
    assert d["median"] == 3 and d["q25"] == 2 and d["q75"] == 4 and d["min"] == 1 and d["max"] == 5 and d["n"] == 5


def test_end_to_end_tables_and_figures(tmp_path):
    runs, rng = tmp_path / "runs", np.random.default_rng(1)
    write(runs, full("moons", rng) + full("circles", rng, sdps_shift=0.0))
    assert M.main(["--runs", str(runs), "--tables", str(tmp_path / "t"), "--figures", str(tmp_path / "f")]) == 0
    t = tmp_path / "t"
    for name in ("summary_by_dataset.csv", "wilcoxon_ari.csv", "wilcoxon_fitness.csv", "sdps_vs_deterministic.csv", "summary.md"):
        assert (t / name).stat().st_size > 0, name
    md = (t / "summary.md").read_text()
    assert "moons" in md and "circles" in md and "tree1" in md and "records read: 364" in md
    import csv
    wil = list(csv.DictReader(open(t / "wilcoxon_ari.csv")))
    assert len(wil) == 2 * len(M.BASELINES)
    by = {(r["dataset"], r["baseline"]): r for r in wil}
    assert by[("moons", "random_search")]["significant"] == "True"          # shift of 0.2 vs sd 0.05
    assert by[("circles", "random_search")]["significant"] == "False"       # no shift
    fit = list(csv.DictReader(open(t / "wilcoxon_fitness.csv")))
    assert all(float(r["median_diff"]) < 0 for r in fit)                    # SDPS f is lower in the synthetic data
    det = list(csv.DictReader(open(t / "sdps_vs_deterministic.csv")))
    assert {r["reference"] for r in det} == {"dbscan", "cc_diagnostic"}
    for d in ("moons", "circles"):
        for kind in ("boxplot_ari", "convergence"):
            p = tmp_path / "f" / f"{kind}_{d}.svg"
            assert p.stat().st_size > 1000 and ET.parse(p).getroot().tag.endswith("svg")


def test_incomplete_runs_are_refused_unless_allowed(tmp_path):
    runs, rng = tmp_path / "runs", np.random.default_rng(2)
    recs = [r for r in full("moons", rng) if not (r["method"] == "sdps" and r["seed"] == 7)]
    write(runs, recs)
    args = ["--runs", str(runs), "--tables", str(tmp_path / "t"), "--figures", str(tmp_path / "f"), "--no-figures"]
    assert M.main(args) == 2 and not (tmp_path / "t").exists()
    assert M.main(args + ["--allow-incomplete"]) == 0


def test_mixed_code_versions_are_flagged(tmp_path, capsys):
    runs, rng = tmp_path / "runs", np.random.default_rng(3)
    recs = full("moons", rng)
    recs[0] = {**recs[0], "meta": {**META, "code_tree": "tree2"}}
    write(runs, recs)
    M.main(["--runs", str(runs), "--tables", str(tmp_path / "t"), "--no-figures"])
    assert "WARNING" in capsys.readouterr().out


def test_figures_are_deterministic(tmp_path):
    runs, rng = tmp_path / "runs", np.random.default_rng(4)
    write(runs, full("moons", rng))
    for out in ("a", "b"):
        M.main(["--runs", str(runs), "--tables", str(tmp_path / out / "t"), "--figures", str(tmp_path / out / "f")])
    for name in ("boxplot_ari_moons.svg", "convergence_moons.svg"):
        assert (tmp_path / "a" / "f" / name).read_bytes() == (tmp_path / "b" / "f" / name).read_bytes()