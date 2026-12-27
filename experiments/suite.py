"""Held-out benchmark: Gagolewski's clustering suite (v1) and our 15 development sets, all methods, resumable.

python experiments/suite.py --bench DIR --out results/suite --group ours|quick|heavy|told|ablation [--sets dev|held]
Scoring follows the suite: ARI on the points that a reference labels (label 0 = noise is left out), best over references.
"""
import argparse, glob, gzip, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src")]
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from dmep import data, ep, pool, swarm
from dmep.fitness import FitnessConfig, assign, kmax_of
from dmep.graph import zscore
from dmep.valley import precompute_valley
from baselines import extra, random_search, reference, dbscan, kmeanspp
FAM = ("cdc", "fcps", "graves", "other", "sipu", "uci", "wut")
SEEN = {"other/iris", "other/iris5", "uci/wine", "uci/wdbc"}          # already among the development sets
SEEDS = range(10); BENCH = None
def held_out(maxn=10000):
    out = []
    for f in sorted(p for g in FAM for p in glob.glob(f"{BENCH}/{g}/*.data.gz")):
        n = f"{Path(f).parent.name}/{Path(f).name[:-8]}"
        if n not in SEEN and sum(1 for _ in gzip.open(f, "rt")) <= maxn: out.append(n)
    return out
def load(name):
    if "/" not in name: d = data.load(name); return np.asarray(d.X, float), [np.asarray(d.y) + 1]
    X = np.loadtxt(f"{BENCH}/{name}.data.gz", ndmin=2); return X, [np.loadtxt(f, dtype=int) for f in sorted(glob.glob(f"{BENCH}/{name}.labels*.gz"))]
def score(lab, refs, k=None):
    R = [r for r in refs if k is None or r.max() == k]
    return max(adjusted_rand_score(r[r > 0], lab[r > 0]) for r in R), max(normalized_mutual_info_score(r[r > 0], lab[r > 0]) for r in R)
def job(a):
    name, group, out = a; p = Path(out) / group / (name.replace("/", "__") + ".json")
    if p.exists(): return name, group, 0.0
    t0 = time.time(); X, refs = load(name); N = len(X); ks = sorted({int(r.max()) for r in refs}); rec = {"name": name, "N": N, "d": X.shape[1], "k_ref": ks, "m": {}}
    def put(m, f, seeds=SEEDS, k=None):
        R = []
        for s in seeds:
            t = time.perf_counter(); r = f(s); lab, fv = r if isinstance(r, tuple) else (r, None); ar, nm = score(lab, refs, k); R.append((ar, nm, int(len(np.unique(lab))), fv, time.perf_counter() - t))
        q = {"ari": [r[0] for r in R], "nmi": [r[1] for r in R], "k": [r[2] for r in R], "f": [r[3] for r in R], "sec": [r[4] for r in R]}
        if m not in rec["m"] or np.median(q["ari"]) > np.median(rec["m"][m]["ari"]): rec["m"][m] = q       # told-k: best reference
    def evo(P, T, C, rho, cfg, k=0):
        def g(s): e = ep.run_ep(T, C, rho[C], cfg, ep.EPConfig(k_fixed=k), s); return assign(T, e.S)[1], e.f
        return g
    if group == "ours":
        P = precompute_valley(X); S = swarm.SwarmConfig()
        put("dmep", evo(P, P.T, P.C, P.rho, P.cfg)); put("sdps", lambda s: (lambda r: (assign(P.T, r.S)[1], r.f))(swarm.run_swarm(P.T, P.cfg, S, s)))
        put("random_search", lambda s: (lambda r: (assign(P.T, r.S)[1], r.f))(random_search.run_random_search(P.T, P.cfg, S, s)))
        for k in ks:
            if k <= min(P.cfg.kmax, len(P.C)): put("dmep_true_k", evo(P, P.T, P.C, P.rho, P.cfg, k), k=k)
    elif group == "ablation":
        O = pool.precompute(X); put("plain", evo(O, O.T, O.C, O.rho, FitnessConfig.from_N(N)))
        for m, kw in (("no_valley", dict(alpha=0., beta=0.)), ("no_mutual", dict(one_way=1.)), ("fixed_nmin", dict(rel=0.)), ("no_overlap", dict(alpha=0.)), ("no_split", dict(beta=0.))):
            P = precompute_valley(X, **kw); put(m, evo(P, P.T, P.C, P.rho, P.cfg))
    else:
        Z = zscore(X); km = kmax_of(N)
        if group == "quick":
            put("dbscan", lambda s: dbscan.run_dbscan(Z).labels, [0]); put("hdbscan", lambda s: reference.run_hdbscan(Z).labels, [0])
            put("optics", lambda s: extra.optics(Z), [0]); put("classix", lambda s: extra.classix(Z), [0]); put("eigengap", lambda s: extra.eigengap(Z, km), [0])
            from sklearn.cluster import KMeans; from sklearn.metrics import silhouette_score
            def kms(s):
                L = [KMeans(k, n_init=3, random_state=s).fit_predict(Z) for k in range(2, km + 1)]
                return L[int(np.argmax([silhouette_score(Z, l, sample_size=min(N, 2000), random_state=0) for l in L]))]
            put("kmeans_sil", kms)
        elif group == "heavy":
            put("gmm_bic", lambda s: extra.gmm_bic(Z, km, s), range(3)); put("acde", lambda s: extra.acde(Z, km, s)); put("acpso", lambda s: extra.acpso(Z, km, s))
        elif group == "told":
            for k in ks:
                put("genie_k", lambda s: extra.genie_true_k(Z, k), [0], k); put("dpc_k", lambda s: reference.run_dpc_true_k(Z, k).labels, [0], k); put("dpc_knn_k", lambda s: extra.dpc_knn_true_k(Z, k), [0], k)
                put("snn_dpc_k", lambda s: extra.snn_dpc_true_k(Z, k), [0], k); put("fasterpam_k", lambda s: reference.run_fasterpam_true_k(Z, k, s).labels, k=k)
                put("kernel_kmed_k", lambda s: extra.kernel_kmedoids_true_k(Z, k, s), k=k); put("spectral_k", lambda s: reference.run_spectral_true_k(Z, k, s).labels, [0], k); put("kmeans_k", lambda s: kmeanspp._fit(Z, k, s), k=k)
    p.parent.mkdir(parents=True, exist_ok=True); q = p.with_suffix(".tmp"); q.write_text(json.dumps(rec)); os.replace(q, p)
    return name, group, time.time() - t0
if __name__ == "__main__":
    A = argparse.ArgumentParser(); A.add_argument("--bench", required=True); A.add_argument("--out", default=str(ROOT / "results/suite")); A.add_argument("--group", nargs="+", required=True)
    A.add_argument("--sets", nargs="+", default=["dev", "held"]); A.add_argument("--workers", type=int, default=6); A.add_argument("--maxn", type=int, default=10000); a = A.parse_args(); BENCH = a.bench
    names = [n for s in a.sets for n in (data.names() if s == "dev" else held_out(a.maxn) if s == "held" else [s])]
    J = [(n, g, a.out) for g in a.group for n in names]; t = time.time(); bad = 0
    with Pool(a.workers, maxtasksperchild=8) as P:
        H = [(j, P.apply_async(job, (j,))) for j in J]
        for i, (j, h) in enumerate(H):
            try: r = h.get(); print(f"[{i+1}/{len(J)}] {r[1]} {r[0]} {r[2]:.1f}s", flush=True)
            except Exception as e: bad += 1; print(f"[{i+1}/{len(J)}] FAILED {j[:2]} {e!r}", flush=True)
    print(f"done {len(J)} jobs, {bad} failed, {time.time()-t:.0f}s")
