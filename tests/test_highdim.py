"""The high-dimensional sets of experiments/highdim.py: deterministic, right shape and classes, and the random
rotation keeps every pairwise distance (so lifting changes the dimension, not the geometry plus noise)."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]

import highdim  # noqa: E402


def test_sets_are_deterministic_and_shaped():
    for name in ("moons_d10", "circles_d50", "blobs_d200"):
        a, b = highdim.load_hd(name), highdim.load_hd(name)
        D = int(name.rsplit("_d", 1)[1])
        assert a.X.shape == (highdim.N_QUALITY, D)
        assert np.array_equal(a.X, b.X) and np.array_equal(a.y, b.y)
        assert a.k_true == (3 if name.startswith("blobs") else 2)


def test_rotation_preserves_distances():
    X2, _ = highdim.shape2d("moons", 200)
    D = 50
    Z = (X2 - X2.mean(0)) / X2.std(0)
    rng = np.random.default_rng(highdim.data.DATA_SEED + D)
    E = rng.normal(0.0, highdim.NOISE, (Z.shape[0], D - 2))
    unrotated = np.hstack([Z, E])
    lifted = highdim.lift(X2, D)
    d0 = np.linalg.norm(unrotated[:, None] - unrotated[None], axis=-1)
    d1 = np.linalg.norm(lifted[:, None] - lifted[None], axis=-1)
    assert np.allclose(d0, d1, atol=1e-9)


def test_registered_with_the_loader():
    assert highdim.data.load("moons_d100").X.shape[1] == 100
    assert highdim.data.load("iris").X.shape == (150, 4)       # the original loader still works
