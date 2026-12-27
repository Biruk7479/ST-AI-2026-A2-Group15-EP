import numpy as np, pytest
from scipy.sparse.csgraph import minimum_spanning_tree
from dmep import data
from dmep.fitness import FitnessConfig, fitness_terms
from dmep.graph import zscore
from dmep.valley import minimax_rows, mutual_graph, precompute_valley
def brute(H):
    M = H.toarray(); M[M == 0] = np.inf; np.fill_diagonal(M, 0)
    for k in range(len(M)): M = np.minimum(M, np.maximum(M[:, k:k+1], M[k:k+1]))
    return M
@pytest.mark.parametrize("name", ["iris", "blobs_mild"])
def test_minimax_matches_floyd_warshall(name):
    Z = zscore(data.load(name).X); _, H, _, _ = mutual_graph(Z); src = np.arange(0, len(Z), 7)
    want = brute(H)[src]; got = minimax_rows(H, src); fin = np.isfinite(want)
    assert np.allclose(got[fin], want[fin], rtol=1e-5)
    if (~fin).any(): assert np.allclose(got[~fin], 2 * minimum_spanning_tree(H).data.max(), rtol=1e-5)
def test_terms_by_hand_and_plain_fallback():
    P = precompute_valley(data.load("iris").X); V = P.cfg.valley; S = np.array([0, 3, 9]); t = fitness_terms(P.T, S, P.cfg); own = P.T[S].argmin(0); N = own.size
    n = np.bincount(own, minlength=3); pen = np.mean([max(0, 1 - x / max(5, .5 * N / 3)) for x in n])
    ov = np.mean([max(min(1, max(P.core[P.C[s]], P.core[P.C[u]]) / V.M[s, P.C[u]]) for u in S if u != s) for s in S])
    sp = np.mean([1 - P.core[i] / max(P.core[i], V.M[S[own[i]], i]) for i in range(N)])
    assert t.f == pytest.approx(-t.ms + pen + 1e-3 * 3 / P.cfg.kmax + .5 * ov + .25 * sp, abs=1e-6)
    P0 = precompute_valley(data.load("iris").X, alpha=0., beta=0., rel=0.)
    assert fitness_terms(P0.T, S, P0.cfg).f == pytest.approx(fitness_terms(P0.T, S, FitnessConfig.from_N(N)).f, abs=1e-12)
def test_two_nearest_matches_partition():
    from dmep.valley import two_nearest
    rng = np.random.default_rng(0); T = np.round(rng.random((60, 1500)), 2).astype(np.float32)
    for k in (2, 7, 30):
        S = np.sort(rng.choice(60, k, replace=False)); D = T[S]; P = np.partition(D, 1, axis=0); own, a, b = two_nearest(T, S)
        assert (own == D.argmin(0)).all() and (a == P[0]).all() and (b == P[1]).all()
