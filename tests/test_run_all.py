"""Task 5a runner (experiments/run_all.py). Tiny swarm and WOA budgets, one small dataset, no network."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import run_all                                                      # noqa: E402
from dmep import data                                               # noqa: E402

CHEAP = ["sdps", "random_search", "kmeanspp_true_k", "woa_true_k", "dbscan", "cc_diagnostic"]


@pytest.fixture()
def tiny(tmp_path, monkeypatch):
    d = yaml.safe_load(run_all.DEFAULT_YAML.read_text())
    d["swarm"]["P"], d["swarm"]["Tmax"] = 6, 5
    p = tmp_path / "tiny.yaml"
    p.write_text(yaml.safe_dump(d))
    monkeypatch.setattr(run_all, "WOA_P", 6)
    monkeypatch.setattr(run_all, "WOA_TMAX", 5)
    run_all._CACHE.clear()
    return p


def go(tiny, out, *extra, methods=CHEAP):
    return run_all.main(["--datasets", "blobs_convex", "--methods", *methods, "--seeds", "0-1", "--out", str(out),
                         "--defaults", str(tiny), "--workers", "1", *extra])


def test_records_and_required_fields(tiny, tmp_path):
    out = tmp_path / "runs"
    assert go(tiny, out, "--allow-dirty") == 0
    d = out / "blobs_convex"
    names = sorted(p.name for p in d.glob("*.json"))
    assert names == sorted([f"{m}_s{s}.json" for m in CHEAP[:4] for s in (0, 1)] + ["dbscan_det.json", "cc_diagnostic_det.json"])
    r = json.loads((d / "sdps_s1.json").read_text())
    for key in ("dataset", "method", "seed", "n", "d", "k_true", "k", "ari", "nmi", "labels_hash", "cluster_sizes",
                "medoid_data_indices", "evaluations", "best_so_far", "seconds", "precompute_seconds", "method_config",
                "extra", "meta"):
        assert key in r, key
    assert r["seed"] == 1 and r["evaluations"] == 6 * 6 and len(r["best_so_far"]) == 6 and len(r["labels"]) == 500
    assert {"mean_f", "gbest_k"} <= set(r["extra"]) and len(r["medoid_data_indices"]) == r["k"]
    for key in ("defaults_hash", "git", "code_tree", "timestamp", "numpy", "sklearn"):
        assert key in r["meta"]
    w = json.loads((d / "woa_true_k_s0.json").read_text())
    assert w["evaluations"] == 36 and w["k"] == 3 and w["method_config"]["P"] == 6
    k = json.loads((d / "kmeanspp_true_k_s0.json").read_text())
    assert k["medoid_data_indices"] is None and k["evaluations"] is None
    db = json.loads((d / "dbscan_det.json").read_text())
    assert db["seed"] is None and "noise_fraction" in db["extra"] and -1.0 <= db["ari"] <= 1.0


def test_resume_skips_finished_records(tiny, tmp_path, capsys):
    out = tmp_path / "runs"
    go(tiny, out, "--allow-dirty")
    before = {p: p.stat().st_mtime_ns for p in out.rglob("*.json")}
    capsys.readouterr()
    assert go(tiny, out, "--allow-dirty") == 0
    assert "0 to run" in capsys.readouterr().out
    assert before == {p: p.stat().st_mtime_ns for p in out.rglob("*.json")}


def test_same_seed_gives_same_result(tiny, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    go(tiny, a, "--allow-dirty")
    run_all._CACHE.clear()
    go(tiny, b, "--allow-dirty")
    for name in ("sdps_s0.json", "random_search_s1.json", "woa_true_k_s0.json", "kmeanspp_true_k_s1.json"):
        x, y = (json.loads((o / "blobs_convex" / name).read_text()) for o in (a, b))
        assert x["labels_hash"] == y["labels_hash"] and x["medoid_data_indices"] == y["medoid_data_indices"], name
        assert x["best_so_far"] == y["best_so_far"]


def test_mixed_code_versions_are_refused(tiny, tmp_path):
    out = tmp_path / "runs"
    go(tiny, out, "--allow-dirty")
    p = out / "blobs_convex" / "sdps_s0.json"
    r = json.loads(p.read_text())
    r["meta"]["code_tree"] = "someothercode"
    p.write_text(json.dumps(r))
    assert go(tiny, out, "--allow-dirty") == 4


def test_dirty_tree_is_refused(tiny, tmp_path, monkeypatch):
    monkeypatch.setattr(run_all, "git_state", lambda: {"commit": "abc", "dirty": True})
    out = tmp_path / "runs"
    assert go(tiny, out) == 3 and not out.exists()


def test_failed_task_writes_nothing_and_is_retried(tiny, tmp_path, monkeypatch):
    out = tmp_path / "runs"
    orig = run_all.run_method

    def flaky(method, *a, **k):
        if method == "sdps":
            raise RuntimeError("boom")
        return orig(method, *a, **k)

    monkeypatch.setattr(run_all, "run_method", flaky)
    assert go(tiny, out, "--allow-dirty") == 1
    assert not list((out / "blobs_convex").glob("sdps_*.json")) and (out / "blobs_convex" / "dbscan_det.json").exists()
    assert not list(out.rglob("*.tmp"))
    monkeypatch.setattr(run_all, "run_method", orig)
    assert go(tiny, out, "--allow-dirty") == 0 and (out / "blobs_convex" / "sdps_s0.json").exists()


def test_methods_never_receive_labels(tiny, monkeypatch):
    ds, pre, fcfg = run_all.prep("blobs_convex", yaml.safe_load(tiny.read_text()))
    seen = []

    def spy(name):
        orig = getattr(run_all, name)

        def wrapped(*a, **k):
            seen.append((name, a, k))
            return orig(*a, **k)
        monkeypatch.setattr(run_all, name, wrapped)

    for n in ("run_kmeanspp_true_k", "run_woa_true_k", "run_dbscan", "run_kmeanspp_ksel", "run_woa_ksel"):
        spy(n)
    defaults = yaml.safe_load(tiny.read_text())
    for m in ("kmeanspp_true_k", "woa_true_k", "dbscan"):
        run_all.run_method(m, ds, pre, fcfg, 0, defaults)
    assert len(seen) == 3
    for name, a, k in seen:
        for v in list(a) + list(k.values()):
            if isinstance(v, np.ndarray) and v.ndim == 1:
                assert not np.array_equal(v, ds.y), name
        if name.endswith("true_k"):
            assert isinstance(a[1], int) and a[1] == ds.k_true


def test_plan_orders_big_datasets_first_and_counts_done(tmp_path):
    sizes = {"iris": 150, "digits": 1797}
    jobs, done = run_all.plan(["iris", "digits"], ["sdps", "dbscan"], [0, 1], tmp_path, sizes)
    assert done == 0 and [j[0] for j in jobs[:3]] == ["digits"] * 3 and len(jobs) == 6
    assert ("digits", "dbscan", None) in jobs and ("digits", "dbscan", 0) not in jobs


def test_report_times_prints_projection(tiny, tmp_path, capsys):
    out = tmp_path / "runs"
    go(tiny, out, "--allow-dirty")
    capsys.readouterr()
    run_all.report_times(out, 4)
    txt = capsys.readouterr().out
    assert "projected serial time for 30 seeds" in txt and "sdps" in txt


def test_code_tree_is_a_short_hash():
    t = run_all.code_tree()
    assert t == "unknown" or (len(t) == 12 and int(t, 16) >= 0)