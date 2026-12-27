"""Competitors added for the journal version. Inputs are label-free: z-scored Z, and k only for the *_true_k methods.

Find k:  classix, optics (constants chosen on the development sets, like ours), eigengap (spectral), gmm_bic,
         acde (Das et al. 2008) and acpso: activation-threshold encodings that minimise the Davies-Bouldin index.
Told k:  genie, dpc_knn (Du et al. 2016), snn_dpc (Liu et al. 2018), kernel k-medoids (FasterPAM on RBF distances).
ACDE, ACPSO, DPC-KNN and SNN-DPC are our implementations from the published descriptions.
"""
from __future__ import annotations

import warnings

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh
from sklearn.neighbors import NearestNeighbors


def relabel(lab):
    return np.unique(lab, return_inverse=True)[1].astype(np.int64)


def classix(Z, radius=0.3, minpts=5):
    from classix import CLASSIX
    return relabel(CLASSIX(radius=radius, minPts=minpts, group_merging="distance", verbose=0).fit(Z).labels_)


def optics(Z, min_samples=20, xi=0.1):
    from sklearn.cluster import OPTICS
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return relabel(OPTICS(min_samples=min_samples, xi=xi, min_cluster_size=max(5, len(Z) // 100)).fit_predict(Z))


def eigengap(Z, kmax, K=10):
    from sklearn.cluster._spectral import cluster_qr
    N = len(Z); A = NearestNeighbors(n_neighbors=K).fit(Z).kneighbors_graph(); A = 0.5 * (A + A.T)
    s = 1.0 / np.sqrt(np.maximum(np.asarray(A.sum(1)).ravel(), 1e-12)); L = sparse.diags(s) @ A @ sparse.diags(s)
    q = min(kmax + 1, N - 2)
    w, V = eigsh(L + sparse.identity(N), k=q, which="LA", v0=np.ones(N), tol=1e-6)
    o = np.argsort(-w); w, V = w[o], V[:, o]
    k = 2 + int(np.argmax(w[1:q - 1] - w[2:q]))
    return relabel(cluster_qr(V[:, :k]))


def gmm_bic(Z, kmax, seed):
    from sklearn.mixture import GaussianMixture
    best = None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k in range(2, kmax + 1):
            if len(Z) <= k * (Z.shape[1] + 1): break
            g = GaussianMixture(k, covariance_type="full", reg_covar=1e-4, max_iter=100, random_state=seed).fit(Z)
            b = g.bic(Z)
            if best is None or b < best[0]: best = (b, g)
    return relabel(best[1].predict(Z))


def _db_index(Z, V, act):
    """Davies-Bouldin index of the active centroids (rows of V) and the labels; empty clusters are ignored."""
    C = V[act]; d2 = np.maximum((Z * Z).sum(1)[:, None] - 2 * Z @ C.T + (C * C).sum(1), 0); lab = d2.argmin(1)
    n = np.bincount(lab, minlength=len(C)); ok = n >= 2
    if ok.sum() < 2: return 1e6, lab
    sc = np.bincount(lab, np.sqrt(d2[np.arange(len(Z)), lab]), len(C))[ok] / n[ok]; C = C[ok]
    M = np.sqrt(np.maximum((C * C).sum(1)[:, None] - 2 * C @ C.T + (C * C).sum(1), 1e-12)); R = (sc[:, None] + sc) / M
    np.fill_diagonal(R, -np.inf)
    return float(R.max(1).mean()), lab


def _auto(Z, kmax, seed, kind, P=30, G=100):
    rng = np.random.default_rng(seed); N, d = Z.shape; lo, hi = Z.min(0), Z.max(0)
    X = np.concatenate([rng.random((P, kmax)), Z[rng.integers(N, size=(P, kmax))].reshape(P, -1)], 1)
    span = np.concatenate([np.ones(kmax), np.tile(hi - lo, kmax)]); low = np.concatenate([np.zeros(kmax), np.tile(lo, kmax)])
    def ev(x):
        a = x[:kmax] > 0.5
        if a.sum() < 2: x[rng.choice(kmax, 2, replace=False)] = 0.5 + 0.5 * rng.random(2); a = x[:kmax] > 0.5
        return _db_index(Z, x[kmax:].reshape(kmax, d), a)[0]
    F = np.array([ev(x) for x in X]); pb, pf = X.copy(), F.copy(); Vel = np.zeros_like(X)
    for t in range(G):
        if kind == "de":
            CR = 1.0 - 0.5 * t / G
            for i in range(P):
                a, b, c = rng.choice([j for j in range(P) if j != i], 3, replace=False)
                u = np.where(rng.random(X.shape[1]) < CR, X[c] + 0.5 * (1 + rng.random()) * (X[a] - X[b]), X[i])
                u = np.clip(u, low, low + span); f = ev(u)
                if f <= F[i]: X[i], F[i] = u, f
            pb, pf = X, F
        else:
            g = pb[pf.argmin()]; om = 0.9 - 0.5 * t / G
            Vel = np.clip(om * Vel + 1.5 * rng.random(X.shape) * (pb - X) + 1.5 * rng.random(X.shape) * (g - X), -.2 * span, .2 * span)
            X = np.clip(X + Vel, low, low + span)
            for i in range(P):
                f = ev(X[i])
                if f < pf[i]: pb[i], pf[i] = X[i].copy(), f
    x = pb[int(np.argmin(pf))]
    return relabel(_db_index(Z, x[kmax:].reshape(kmax, d), x[:kmax] > 0.5)[1])


def acde(Z, kmax, seed): return _auto(Z, kmax, seed, "de")
def acpso(Z, kmax, seed): return _auto(Z, kmax, seed, "pso")


def genie_true_k(Z, k):
    import genieclust
    return relabel(genieclust.Genie(n_clusters=int(k), gini_threshold=0.3).fit_predict(Z))


def kernel_kmedoids_true_k(Z, k, seed):
    import kmedoids
    from .reference import pairwise_float32
    s = float(np.median(NearestNeighbors(n_neighbors=10).fit(Z).kneighbors()[0][:, -1])) or 1.0
    D = pairwise_float32(Z); np.square(D, out=D); D *= -1.0 / (2 * (2 * s) ** 2); np.exp(D, out=D); D *= -2.0; D += 2.0
    np.maximum(D, 0, out=D); np.sqrt(D, out=D)
    return relabel(kmedoids.fasterpam(D, int(k), init="random", random_state=int(seed), n_cpu=1).labels)


def _delta_assign(Z, rho, k, scale=None, chunk=512):
    n = len(Z); sq = (Z * Z).sum(1); order = np.argsort(-rho, kind="stable"); rank = np.empty(n, np.int64); rank[order] = np.arange(n)
    delta = np.empty(n); nh = np.full(n, -1)
    for s in range(0, n, chunk):
        e = min(n, s + chunk); D = np.sqrt(np.maximum(sq[s:e, None] + sq - 2 * Z[s:e] @ Z.T, 0))
        if scale is not None: D = D * (scale[s:e, None] + scale)
        D = np.where(rank[None] < rank[s:e, None], D, np.inf); nh[s:e] = D.argmin(1); delta[s:e] = D[np.arange(e - s), nh[s:e]]
    top = order[0]; delta[top] = delta[np.isfinite(delta)].max(); cen = list(np.argsort(-(rho * delta), kind="stable")[:k])
    if top not in cen: cen[-1] = top
    return order, nh, cen


def dpc_knn_true_k(Z, k, frac=0.02):
    n = len(Z); K = max(5, int(frac * n)); d = NearestNeighbors(n_neighbors=min(K, n - 1)).fit(Z).kneighbors()[0]
    order, nh, cen = _delta_assign(Z, np.exp(-(d ** 2).mean(1)), k)
    lab = np.full(n, -1); lab[cen] = np.arange(len(cen))
    for i in order:
        if lab[i] < 0: lab[i] = lab[nh[i]]
    return relabel(lab)


def snn_dpc_true_k(Z, k, K=15):
    n = len(Z); K = min(K, n - 1); d, I = NearestNeighbors(n_neighbors=K).fit(Z).kneighbors()
    sets = [dict(zip(a.tolist(), b.tolist())) for a, b in zip(I, d)]
    rho = np.empty(n)
    for i in range(n):                                   # similarity to its K neighbours j that share i and j themselves
        si = {**sets[i], i: 0.0}; v = np.zeros(K)
        for q, j in enumerate(I[i]):
            sj = {**sets[j], int(j): 0.0}; sh = si.keys() & sj.keys()
            if i in sh and int(j) in sh: v[q] = len(sh) ** 2 / max(sum(si[p] + sj[p] for p in sh), 1e-12)
        rho[i] = v.sum()
    order, nh, cen = _delta_assign(Z, rho, k, scale=d.sum(1))
    lab = np.full(n, -1); lab[cen] = np.arange(len(cen)); Q = list(cen)
    while Q:                                             # inevitable subordinates: at least K/2 shared neighbours
        p = Q.pop(0)
        for q in I[p]:
            if lab[q] < 0 and len(sets[p].keys() & sets[q].keys()) >= K / 2: lab[q] = lab[p]; Q.append(int(q))
    left = np.flatnonzero(lab < 0); kk = K
    while left.size:                                     # possible subordinates: the most certain neighbour vote first
        votes = np.array([np.bincount(lab[I[i]][lab[I[i]] >= 0], minlength=k) for i in left]); best = votes.max(1); mx = best.max()
        if mx == 0: break
        t = best == mx; lab[left[t]] = votes[t].argmax(1); left = left[~t]
    for i in order:
        if lab[i] < 0: lab[i] = lab[nh[i]]
    return relabel(lab)
