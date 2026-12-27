"""Scaling with NN-Descent: one fresh process per run, one thread. python experiments/big_scaling.py SET N BACKEND SEED
SET is covertype (d = 54) or moons200 (two moons lifted to 200 dimensions). Appends one row to results/big_scaling.csv."""
import csv, json, os, resource, sys, time
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ[v] = "1"
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
def points(name, n):
    f = ROOT / "data/cache" / f"big_{name}.npz"
    if not f.exists():
        if name == "covertype":
            import gzip, io, zipfile
            with zipfile.ZipFile(ROOT / "data/raw/covertype.zip") as z: g = gzip.open(z.open([m for m in z.namelist() if m.endswith("covtype.data.gz")][0]))
            A = np.empty((581012, 55), np.float32)
            for i, l in enumerate(g): A[i] = np.array(l.split(b","), np.float32)
            A = A[np.random.default_rng(0).permutation(len(A))]; X, y = A[:, :-1], A[:, -1].astype(np.int64)
        else:
            from sklearn.datasets import make_moons
            X, y = make_moons(500000, noise=0.05, random_state=0); X = (X - X.mean(0)) / X.std(0); r = np.random.default_rng(200)
            Q = np.linalg.qr(r.normal(size=(200, 200)))[0].astype(np.float32); B = np.empty((500000, 200), np.float32)
            for s in range(0, 500000, 20000): B[s:s+20000] = np.hstack([X[s:s+20000], r.normal(0, .05, (20000, 198))]).astype(np.float32) @ Q
            X = B
        np.save(str(f)[:-4] + "_X.npy", X); np.savez(f, y=y)
    X = np.array(np.load(str(f)[:-4] + "_X.npy", mmap_mode="r")[:n]); y = np.load(f)["y"][:n]
    sd = X.std(0, dtype=np.float64); X -= X.mean(0, dtype=np.float64).astype(np.float32); X /= np.where(sd > 0, sd, 1).astype(np.float32); return X, y
if __name__ == "__main__":
    name, n, backend, seed = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]); X, y = points(name, n)
    from dmep import ep; from dmep.fitness import assign; from dmep.valley import precompute_valley; from sklearn.metrics import adjusted_rand_score
    if backend == "nnd":
        from pynndescent import NNDescent; NNDescent(np.random.default_rng(0).random((500, 5)).astype(np.float32), n_neighbors=11, n_jobs=1, low_memory=True).neighbor_graph      # compile first
    base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024; t = time.perf_counter()
    P = precompute_valley(X, backend=backend); u = time.perf_counter(); e = ep.run_ep(P.T, P.C, P.rho[P.C], P.cfg, ep.EPConfig(), seed); v = time.perf_counter(); lab = assign(P.T, e.S)[1]
    row = dict(set=name, n=n, d=X.shape[1], backend=backend, seed=seed, graph=P.timings["graph"], pool=P.timings["pool"], minimax=P.timings["minimax"], search=v - u, total=v - t, peak_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, base_mb=base, k=e.k, ari=adjusted_rand_score(y, lab))
    f = ROOT / "results/big_scaling.csv"; new = not f.exists()
    with open(f, "a", newline="") as h:
        w = csv.DictWriter(h, row.keys()); new and w.writeheader(); w.writerow(row)
    print(json.dumps({k: round(x, 3) if isinstance(x, float) else x for k, x in row.items()}))
