"""Dataset loaders (Task 4a). No network: the downloader is replaced by a fake that writes small zips."""
import io
import json
import zipfile

import numpy as np
import pytest

from dmep import data


def _zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, b in files.items():
            z.writestr(n, b)
    return buf.getvalue()


FAKE = {
    "banknote": {"data_banknote_authentication.txt": b"1.0,2.0,3.0,4.0,0\n5.0,6.0,7.0,8.0,1\n9.0,1.0,2.0,3.0,1\n"},
    "seeds": {"seeds_dataset.txt": b"1\t2\t3\t4\t5\t6\t7\t1\n2\t3\t4\t5\t6\t7\t8\t\t2\n3 4 5 6 7 8 9 3\n"},
    "pendigits": {"pendigits.tra": b",".join([b"%d" % i for i in range(16)] + [b"3"]) + b"\n",
                  "pendigits.tes": b",".join([b"%d" % (i + 1) for i in range(16)] + [b"7"]) + b"\n"},
}


@pytest.fixture()
def fake_net(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(data, "CHECKSUMS", tmp_path / "checksums.json")
    calls = []

    def fake_download(url, dest):
        calls.append(url)
        name = dest.stem
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(_zip_bytes(FAKE[name]))

    monkeypatch.setattr(data, "_download", fake_download)
    return calls


@pytest.mark.parametrize("name,shape,k", [("iris", (150, 4), 3), ("wine", (178, 13), 3),
                                          ("breast_cancer", (569, 30), 2), ("digits", (1797, 64), 10)])
def test_sklearn_sets(name, shape, k):
    ds = data.load(name)
    assert ds.X.shape == shape and ds.k_true == k and ds.kind == "sklearn"
    assert ds.X.dtype == np.float64 and set(np.unique(ds.y)) == set(range(k))


@pytest.mark.parametrize("name", data.names("synthetic"))
def test_synthetic_sets_are_deterministic_and_clean(name):
    a, b = data.load(name), data.load(name)
    assert np.array_equal(a.X, b.X) and np.array_equal(a.y, b.y)
    assert a.n in (500,) and np.isfinite(a.X).all() and a.kind == "synthetic"
    assert set(np.unique(a.y)) == set(range(a.k_true))


def test_synthetic_class_structure():
    assert data.load("moons").d == 2 and data.load("moons").k_true == 2
    assert data.load("spirals").k_true == 2 and np.bincount(data.load("spirals").y).tolist() == [250, 250]
    assert np.bincount(data.load("blobs_hard").y).tolist() == [225, 225, 50]
    assert np.bincount(data.load("blobs_mild").y).tolist() == [200, 200, 100]
    assert data.load("blobs_convex").k_true == 3


def test_download_parsers_and_labels(fake_net):
    b = data.load("banknote")
    assert b.X.shape == (3, 4) and b.k_true == 2 and b.kind == "download"
    s = data.load("seeds")
    assert s.X.shape == (3, 7) and s.y.tolist() == [0, 1, 2]
    p = data.load("pendigits")
    assert p.X.shape == (2, 16) and p.y.tolist() == [0, 1]
    assert len(fake_net) == 3


def test_download_happens_once_and_checksums_are_verified(fake_net, tmp_path):
    data.load("banknote")
    data.load("banknote")
    assert len(fake_net) == 1                                   # second load reads the cached zip
    book = json.loads((tmp_path / "checksums.json").read_text())
    assert list(book["banknote"]) == ["data_banknote_authentication.txt"]
    assert len(book["banknote"]["data_banknote_authentication.txt"]) == 64


def test_changed_file_is_rejected(fake_net, tmp_path):
    data.load("banknote")
    zp = tmp_path / "raw" / "banknote.zip"
    zp.write_bytes(_zip_bytes({"data_banknote_authentication.txt": b"1.0,2.0,3.0,4.0,0\n5.0,6.0,7.0,8.0,1\n"}))
    with pytest.raises(ValueError, match="checksum mismatch"):
        data.load("banknote")


def test_missing_member_and_failed_download_give_clear_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(data, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(data, "CHECKSUMS", tmp_path / "c.json")

    def boom(url, dest):
        raise OSError("no network")
    monkeypatch.setattr(data, "_download", boom)
    with pytest.raises(RuntimeError, match="could not download seeds"):
        data.load("seeds")
    assert not (tmp_path / "raw" / "seeds.zip").exists()
    monkeypatch.setattr(data, "_download", lambda u, d: (d.parent.mkdir(parents=True, exist_ok=True),
                                                         d.write_bytes(_zip_bytes({"other.txt": b"x"}))))
    with pytest.raises(RuntimeError, match="has no file"):
        data.load("seeds")


def test_unknown_name():
    with pytest.raises(KeyError):
        data.load("nope")


def test_no_algorithm_module_imports_data():
    import ast
    from pathlib import Path
    for mod in ("graph", "pool", "fitness", "decode", "swarm"):
        tree = ast.parse((Path(data.__file__).parent / f"{mod}.py").read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert node.module != "data" and "data" not in [a.name for a in node.names if node.level]