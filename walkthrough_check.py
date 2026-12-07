"""Toy 1-iteration walkthrough (pool m=4, k=2, 2 agents). Pure numpy.
Becomes tests/test_walkthrough.py: every number in DESIGN.md section 8 must match this output."""
import numpy as np

# Toy geodesic table Tt[j, i] = D_G(pool point j, data point i); cross-group distance capped at Lambda=10
# data x1..x6; pool = x1, x2, x4, x5 ; groups A={x1,x2,x3}, B={x4,x5,x6}
L = 10.0
Tt = np.array([[0, 1, 2, L, L, L],
               [1, 0, 1, L, L, L],
               [L, L, L, 0, 1, 2],
               [L, L, L, 1, 0, 1]], dtype=float)
KMIN, KMAX, EPS, LAM, NMIN = 2, 3, 1e-3, 1.0, 2   # toy overrides: kmax=3, n_min=2
W, C1, C2 = 0.85, 1.5, 1.5                         # omega_t at t=1 of T=10: 0.9-(0.9-0.4)*0.1
sig = lambda z: 1 / (1 + np.exp(-z))

def fitness(S):
    D = Tt[S]                                  # k x N gather
    P = np.sort(D, axis=0)
    a, b = P[0], P[1]
    s = np.where(np.maximum(a, b) > 0, (b - a) / np.maximum(a, b), 0.0)
    own = D.argmin(axis=0)
    n = np.bincount(own, minlength=len(S))
    pen = np.mean(np.maximum(0, 1 - n / NMIN))
    return -s.mean() + LAM * pen + EPS * len(S) / KMAX, s.mean(), pen, n

def decode(u, kappa):
    k = int(np.clip(round(kappa), KMIN, KMAX))
    return sorted(np.argsort(-u)[:k].tolist())   # deterministic top-k (tie-break priorities omitted in toy)

def ind(S, m=4):
    x = np.zeros(m); x[S] = 1; return x

agents = [dict(u=np.array([0.8, -0.5, 0.3, -1.0]), kappa=2.0),
          dict(u=np.array([-0.3, 0.6, 0.9, -0.7]), kappa=3.0)]
for a in agents:
    a.update(v=np.zeros(4), nu=0.0)
    a["S"] = decode(a["u"], a["kappa"]); a["f"] = fitness(a["S"])[0]
    a["pb"], a["pbk"], a["pbf"] = a["S"], len(a["S"]), a["f"]
g = min(agents, key=lambda a: a["pbf"]); gb, gbk, gbf = g["pb"], g["pbk"], g["pbf"]
print("t=0:", [(a["S"], round(a["f"], 5)) for a in agents], "gbest", gb, round(gbf, 5))

R = [dict(r1=np.array([.5, .2, .8, .4]), r2=np.array([.3, .6, .1, .9]), s1=0.4, s2=0.7),
     dict(r1=np.array([.7, .1, .5, .9]), r2=np.array([.2, .8, .6, .3]), s1=0.5, s2=0.6)]
for a, r in zip(agents, R):
    sg = sig(a["u"])
    a["v"] = W * a["v"] + C1 * r["r1"] * (ind(a["pb"]) - sg) + C2 * r["r2"] * (ind(gb) - sg)
    a["u"] = np.clip(a["u"] + np.clip(a["v"], -2, 2), -6, 6)
    a["nu"] = W * a["nu"] + C1 * r["s1"] * (a["pbk"] - a["kappa"]) + C2 * r["s2"] * (gbk - a["kappa"])
    a["kappa"] = float(np.clip(a["kappa"] + a["nu"], KMIN, KMAX))
    S = decode(a["u"], a["kappa"]); f, ms, pen, n = fitness(S)
    print("agent: v", a["v"].round(3), "u", a["u"].round(3), "nu", round(a["nu"], 3),
          "kappa", round(a["kappa"], 3), "S", S, "f", round(f, 5), "MS", round(ms, 4), "pen", round(pen, 4), "n", n)
    if f < a["pbf"]:
        a["pb"], a["pbk"], a["pbf"] = S, len(S), f; print("   pbest updated")
    if f < gbf:
        gb, gbk, gbf = S, len(S), f; print("   gbest updated")
# initial fitness details
for S in ([0, 2], [0, 1, 2], [1, 3]):
    print(S, [round(x, 5) if not isinstance(x, np.ndarray) else x.tolist() for x in fitness(S)])
