import numpy as np
import pytest

from dmep.decode import TIE_SCALE, decode, draw_priorities, effective_k, top_k


@pytest.mark.parametrize("kappa,expected", [(2.4, 2), (2.6, 3), (2.5, 2), (3.5, 4), (1.2, 2), (-3.0, 2), (9.9, 5), (100.0, 5)])
def test_effective_k(kappa, expected):
    assert effective_k(kappa, kmin=2, kmax=5, m=20) == expected      # 2.5 -> 2 and 3.5 -> 4: round half to even


def test_effective_k_capped_by_pool_size():
    assert effective_k(8.0, kmin=2, kmax=8, m=6) == 6
    with pytest.raises(ValueError):
        effective_k(3.0, kmin=2, kmax=8, m=1)


def test_random_inputs_always_feasible():
    rng = np.random.default_rng(0)
    for _ in range(300):
        m = int(rng.integers(5, 80))
        kmin, kmax = 2, int(rng.integers(2, 31))
        u = rng.uniform(-6, 6, m)
        pi = draw_priorities(rng, m)
        kappa = rng.uniform(kmin, kmax)
        S = decode(u, kappa, pi, kmin, kmax)
        assert S.dtype.kind == "i" and len(S) == len(set(S.tolist()))
        assert kmin <= len(S) <= min(kmax, m)
        assert S.min() >= 0 and S.max() < m
        assert np.all(np.diff(S) > 0)                                  # sorted ascending (C1)


def test_matches_slow_reference_and_picks_the_k_largest():
    rng = np.random.default_rng(1)
    for _ in range(200):
        m = int(rng.integers(5, 60))
        u, pi = rng.normal(size=m), draw_priorities(rng, m)
        kappa = rng.uniform(2, 10)
        S = decode(u, kappa, pi, 2, 10)
        key = u + TIE_SCALE * pi
        k = min(max(int(round(kappa)), 2), 10, m)
        ref = sorted(sorted(range(m), key=lambda i: (-key[i], i))[:k])
        assert S.tolist() == ref
        outside = np.setdiff1d(np.arange(m), S)
        if outside.size:
            assert key[S].min() > key[outside].max()


def test_pi_breaks_exact_ties_of_u():
    u = np.zeros(10)
    pi = np.array([0.1, 0.9, 0.3, 0.8, 0.2, 0.7, 0.4, 0.6, 0.5, 0.0])
    assert decode(u, 3.0, pi, 2, 5).tolist() == [1, 3, 5]             # the 3 largest pi
    assert decode(u, 3.0, pi[::-1].copy(), 2, 5).tolist() != [1, 3, 5]  # another pi -> another set


def test_pi_never_overrides_real_differences_in_u():
    rng = np.random.default_rng(2)
    u = np.arange(20) * 1e-3                                           # gaps (1e-3) >> TIE_SCALE
    for _ in range(20):
        pi = draw_priorities(rng, 20)
        assert decode(u, 4.0, pi, 2, 8).tolist() == [16, 17, 18, 19]


def test_k_equals_m_returns_everything():
    assert decode(np.array([0.3, -1.0, 2.0]), 3.0, np.zeros(3), 2, 3).tolist() == [0, 1, 2]


def test_deterministic():
    rng = np.random.default_rng(3)
    u, pi = rng.normal(size=40), draw_priorities(rng, 40)
    assert np.array_equal(decode(u, 7.3, pi, 2, 20), decode(u.copy(), 7.3, pi.copy(), 2, 20))


def test_top_k_sorted():
    assert top_k(np.array([0.1, 0.9, 0.5, 0.7]), 2).tolist() == [1, 3]


def test_draw_priorities_seeded():
    a = draw_priorities(np.random.default_rng(5), 50)
    b = draw_priorities(np.random.default_rng(5), 50)
    c = draw_priorities(np.random.default_rng(6), 50)
    assert a.shape == (50,) and a.min() >= 0 and a.max() < 1
    assert np.array_equal(a, b) and not np.array_equal(a, c)