"""Dataset loaders (DESIGN.md section 9, Task 4a). Returns X (float64) and y (int, 0..k-1).

y is for EVALUATION only (ARI/NMI, k_true for the true-k baselines). No algorithm module imports this file.
Kinds: synthetic (generated, fixed data seed 1234), sklearn (built in, offline), download (UCI zip fetched once
into data/raw/, content hashes in data/checksums.json: trust on first use, verified on every later load).
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.datasets import (load_breast_cancer, load_digits, load_iris, load_wine, make_blobs,
                              make_circles, make_moons)

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CHECKSUMS = DATA_DIR / "checksums.json"
DATA_SEED = 1234                      # DESIGN.md section 9: synthetic sets use one fixed data seed
N_SYNTH = 500
_CENTERS_VARIED = [[-6, 0], [6, 0], [0, 12]]        # same as experiments/diagnostics.py (C17)


@dataclass(frozen=True, eq=False)
class Dataset:
    name: str
    X: np.ndarray
    y: np.ndarray
    kind: str
    source: str

    @property
    def n(self) -> int:
        return int(self.X.shape[0])

    @property
    def d(self) -> int:
        return int(self.X.shape[1])

    @property
    def k_true(self) -> int:
        return int(np.unique(self.y).size)


def _relabel(y) -> np.ndarray:
    """Map arbitrary class codes to 0..k-1. O(N log N)."""
    return np.unique(np.asarray(y), return_inverse=True)[1].ravel().astype(np.int64)


def make_spirals(n: int = N_SYNTH, noise: float = 0.3, seed: int = DATA_SEED):
    """Two interleaved Archimedean spirals (r = t, second arm rotated by pi), Gaussian noise sd `noise`. O(n)."""
    rng = np.random.default_rng(seed)
    Xs, ys = [], []
    for c, nc in enumerate((n // 2, n - n // 2)):
        t = rng.uniform(0.25, 1.0, nc) * 3.0 * np.pi
        a = t + c * np.pi
        Xs.append(np.c_[t * np.cos(a), t * np.sin(a)] + rng.normal(0.0, noise, (nc, 2)))
        ys.append(np.full(nc, c))
    X, y = np.vstack(Xs), np.concatenate(ys)
    p = rng.permutation(n)
    return X[p], y[p]


SYNTHETIC = {
    "moons": lambda: make_moons(n_samples=N_SYNTH, noise=0.05, random_state=DATA_SEED),
    "circles": lambda: make_circles(n_samples=N_SYNTH, factor=0.5, noise=0.05, random_state=DATA_SEED),
    "moons_noisy": lambda: make_moons(n_samples=N_SYNTH, noise=0.15, random_state=DATA_SEED),
    "circles_noisy": lambda: make_circles(n_samples=N_SYNTH, factor=0.5, noise=0.08, random_state=DATA_SEED),
    "spirals": lambda: make_spirals(),
    "blobs_mild": lambda: make_blobs(n_samples=[200, 200, 100], centers=_CENTERS_VARIED,
                                     cluster_std=[0.5, 0.5, 1.5], random_state=DATA_SEED),
    "blobs_hard": lambda: make_blobs(n_samples=[225, 225, 50], centers=_CENTERS_VARIED,
                                     cluster_std=[0.5, 0.5, 2.5], random_state=DATA_SEED),
    "blobs_convex": lambda: make_blobs(n_samples=500, centers=[[-6, -4], [6, -4], [0, 7]],
                                       cluster_std=1.0, random_state=DATA_SEED),
}
SKLEARN = {"iris": load_iris, "wine": load_wine, "breast_cancer": load_breast_cancer, "digits": load_digits}


def _csv(b: bytes) -> np.ndarray:
    return np.loadtxt(io.BytesIO(b), delimiter=",", ndmin=2)


def _parse_banknote(f):
    a = _csv(f["data_banknote_authentication.txt"])
    return a[:, :4], a[:, 4]


def _parse_seeds(f):
    a = np.loadtxt(io.BytesIO(f["seeds_dataset.txt"]), ndmin=2)     # whitespace-separated, runs of tabs allowed
    return a[:, :7], a[:, 7]


def _parse_pendigits(f):
    a = np.vstack([_csv(f["pendigits.tra"]), _csv(f["pendigits.tes"])])
    return a[:, :16], a[:, 16]


_UCI = "https://archive.ics.uci.edu/static/public/"
DOWNLOADS = {   # name: (url, members inside the zip, parser). The seeds URL is not verified from here.
    "banknote": (_UCI + "267/banknote+authentication.zip", ("data_banknote_authentication.txt",), _parse_banknote),
    "seeds": (_UCI + "236/seeds.zip", ("seeds_dataset.txt",), _parse_seeds),
    "pendigits": (_UCI + "81/pen%2Bbased%2Brecognition%2Bof%2Bhandwritten%2Bdigits.zip",
                  ("pendigits.tra", "pendigits.tes"), _parse_pendigits),
}


def _download(url: str, dest: Path) -> None:
    """Fetch url to dest. The only function that touches the network (tests replace it)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (assignment-2 loader)"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as fh:
        shutil.copyfileobj(r, fh)


def _members(name: str, url: str, members: tuple) -> dict:
    """Bytes of each wanted file inside the (cached) zip. Downloads once. O(file size)."""
    zpath = RAW_DIR / f"{name}.zip"
    if not zpath.exists():
        try:
            _download(url, zpath)
        except Exception as e:                                       # noqa: BLE001
            zpath.unlink(missing_ok=True)
            raise RuntimeError(f"could not download {name} from {url}: {e}. Download it by hand and save the zip as "
                               f"{zpath}.") from e
    out = {}
    with zipfile.ZipFile(zpath) as z:
        by_base = {Path(n).name: n for n in z.namelist()}
        for m in members:
            if m not in by_base:
                raise RuntimeError(f"{zpath} has no file {m}; it contains {sorted(by_base)}")
            out[m] = z.read(by_base[m])
    return out


def verify_checksums(name: str, contents: dict) -> str:
    """Trust on first use: record sha256 of each data file in CHECKSUMS; on later loads they must match."""
    book = json.loads(CHECKSUMS.read_text()) if CHECKSUMS.exists() else {}
    got = {m: hashlib.sha256(b).hexdigest() for m, b in contents.items()}
    if name not in book:
        book[name] = got
        CHECKSUMS.parent.mkdir(parents=True, exist_ok=True)
        CHECKSUMS.write_text(json.dumps(book, indent=1, sort_keys=True))
        return "recorded"
    if book[name] != got:
        raise ValueError(f"checksum mismatch for {name}: recorded {book[name]}, got {got}")
    return "verified"


def names(kind: str | None = None) -> list:
    groups = {"synthetic": list(SYNTHETIC), "sklearn": list(SKLEARN), "download": list(DOWNLOADS)}
    return [n for k, v in groups.items() if kind in (None, k) for n in v]


def load(name: str) -> Dataset:
    """Load one dataset by name. X is float64 (N, d), y is int64 0..k-1. Raises ValueError on NaN or inf."""
    if name in SYNTHETIC:
        X, y = SYNTHETIC[name]()
        ds = Dataset(name, np.asarray(X, float), _relabel(y), "synthetic", f"generated, data seed {DATA_SEED}")
    elif name in SKLEARN:
        b = SKLEARN[name]()
        ds = Dataset(name, np.asarray(b.data, float), _relabel(b.target), "sklearn", "sklearn built-in")
    elif name in DOWNLOADS:
        url, members, parse = DOWNLOADS[name]
        files = _members(name, url, members)
        status = verify_checksums(name, files)
        X, y = parse(files)
        ds = Dataset(name, np.asarray(X, float), _relabel(y), "download", f"{url} (checksum {status})")
    else:
        raise KeyError(f"unknown dataset {name!r}; known: {names()}")
    if not np.isfinite(ds.X).all():
        raise ValueError(f"{name}: X has NaN or inf")
    return ds