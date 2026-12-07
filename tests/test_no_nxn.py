"""DESIGN.md section 13 / claim (a): no N x N object is ever built.

Two complementary checks at N = 5,000, each on a low-dimensional and a 50-feature input (a brute-force
kNN would build an N x N distance block in high dimension):

1. tracemalloc: peak traced memory of the whole precompute + 300 fitness evaluations stays below
   N^2 bytes (25 MB). This is stricter than "no single allocation >= N^2 bytes", because the peak is the
   *sum* of live allocations. Blind spot (clarification C5): tracemalloc sees Python/numpy allocations only,
   not memory allocated inside scipy/sklearn C or Cython code.
2. Process memory (Linux): the growth of the peak resident set size during precompute, measured in a fresh
   subprocess, stays below 2 N^2 bytes (50 MB). That covers C-side allocations, and any dense N x N float32
   (100 MB) or float64 (200 MB) block would exceed it. Supplementary guard, not part of the spec text.
"""
import os
import subprocess
import sys
import textwrap
import tracemalloc
from pathlib import Path

import numpy as np
import pytest
from sklearn.datasets import make_blobs, make_moons

from dmep.fitness import FitnessConfig, assign, fitness_terms
from dmep.pool import pool_size, precompute

N = 5_000
ROOT = Path(__file__).resolve().parents[1]


def _make(name):
    if name == "moons_2d":
        return make_moons(n_samples=N, noise=0.05, random_state=0)[0]
    return make_blobs(n_samples=N, n_features=50, centers=8, random_state=0)[0]


# ---- 1. tracemalloc -----------------------------------------------------------------------
def _pipeline_peak(X):
    """Peak traced bytes of: precompute + 300 fitness evaluations (k up to kmax) + a partition."""
    cfg = FitnessConfig.from_N(len(X))
    rng = np.random.default_rng(0)
    tracemalloc.start()
    try:
        pre = precompute(X)
        for _ in range(300):
            S = rng.choice(len(pre.C), size=int(rng.integers(cfg.kmin, cfg.kmax + 1)), replace=False)
            fitness_terms(pre.T, S, cfg)
        assign(pre.T, S)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return pre, peak


def test_tracemalloc_is_not_vacuous():
    """A deliberately dense N x N float32 matrix must exceed the threshold, or the tests below prove nothing."""
    tracemalloc.start()
    try:
        _ = np.zeros((N, N), dtype=np.float32)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert peak >= N * N


@pytest.mark.parametrize("name", ["moons_2d", "blobs_50d"])
def test_no_nxn_object_tracemalloc(name):
    pre, peak = _pipeline_peak(_make(name))
    assert pre.T.shape == (pool_size(N), N)                    # the only big table is m x N
    assert pre.G.nnz <= 2 * N * pre.K                           # graph is sparse
    assert peak < N * N, f"{name}: peak traced memory {peak/1e6:.1f} MB >= N^2 = {N*N/1e6:.1f} MB"
    print(f"\n{name}: tracemalloc peak {peak/1e6:.1f} MB vs N^2 = {N*N/1e6:.1f} MB; T = {pre.T.nbytes/1e6:.1f} MB")


# ---- 2. process memory (covers C-side allocations) ------------------------------------------
_TEMPLATE = """
import numpy as np


def hwm():                                # VmHWM: high-water RSS of THIS process image, KiB
    return int([l for l in open('/proc/self/status') if l.startswith('VmHWM')][0].split()[1])


from sklearn.datasets import make_blobs, make_moons
from dmep.pool import precompute
N = {N}
X = {make}
precompute(X[:200])                       # warm up imports, BLAS threads, allocator
base = hwm()
{body}
peak = hwm()
print((peak - base) * 1024)               # VmHWM is in KiB
"""


def _rss_growth(name, body):
    make = ("make_moons(n_samples=N, noise=0.05, random_state=0)[0]" if name == "moons_2d"
            else "make_blobs(n_samples=N, n_features=50, centers=8, random_state=0)[0]")
    code = textwrap.dedent(_TEMPLATE).format(N=N, make=make, body=body)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True)
    return int(float(out.stdout.strip().splitlines()[-1]))


linux_only = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="ru_maxrss units differ off Linux")


@linux_only
def test_rss_measurement_is_not_vacuous():
    growth = _rss_growth("moons_2d", "a = np.ones((N, N), dtype=np.float32); a.sum()")
    assert growth > 2 * N * N


@linux_only
def test_rss_measurement_survives_a_large_parent_process():
    """ru_maxrss of a fork+exec child inherits the parent's peak; VmHWM does not. A big parent must not hide growth."""
    big = np.ones(500_000_000 // 8)                          # about 500 MB resident in the parent
    try:
        growth = _rss_growth("moons_2d", "a = np.ones((N, N), dtype=np.float32); a.sum()")
    finally:
        del big
    assert growth > 2 * N * N


@linux_only
@pytest.mark.parametrize("name", ["moons_2d", "blobs_50d"])
def test_no_nxn_object_rss(name):
    growth = _rss_growth(name, "precompute(X)")
    assert growth < 2 * N * N, f"{name}: peak RSS grew by {growth/1e6:.1f} MB >= 2 N^2 = {2*N*N/1e6:.1f} MB"
    print(f"\n{name}: RSS growth {growth/1e6:.1f} MB vs limit {2*N*N/1e6:.1f} MB")