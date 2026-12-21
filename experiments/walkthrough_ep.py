#!/usr/bin/env python
"""One generation of DM-EP by hand, on a toy problem small enough to check with pencil and paper (paper Sec. 3.7).

Six data points x1..x6 in two groups A = {x1, x2, x3} and B = {x4, x5, x6} lying on two separate paths of the
kNN graph (unit edges, so geodesic distances are 1 and 2 inside a group; across groups there is no path and the
table holds the cap Lambda = 10). The candidate pool is {x1, x2, x4, x5}. kmin = 2, kmax = 3, n_min = 2,
lambda = 1, eps = 0.001, mu = 2, q = 2. The random draws are fixed in the script so every number can be checked.
The fitness, mutation and selection code is the real one from src/dmep; tests/test_walkthrough_ep.py pins the output.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dmep.ep import tau_global_of, tau_of                    # noqa: E402
from dmep.fitness import FitnessConfig, fitness_terms        # noqa: E402

L = 10.0
T = np.array([[0, 1, 2, L, L, L],        # pool row 0 = x1
              [1, 0, 1, L, L, L],        # pool row 1 = x2
              [L, L, L, 0, 1, 2],        # pool row 2 = x4
              [L, L, L, 1, 0, 1]],       # pool row 3 = x5
             dtype=np.float32)
NAME = ["x1", "x2", "x4", "x5"]
CFG = FitnessConfig(kmin=2, kmax=3, n_min=2, lam=1.0, eps=1e-3)


def show(S) -> str:
    return "{" + ", ".join(NAME[j] for j in sorted(S)) + "}"


def score(S):
    ft = fitness_terms(T, np.array(S), CFG)
    return ft


def walkthrough(verbose: bool = True) -> dict:
    tau, tau_g = tau_of(CFG.kmax), tau_global_of(CFG.kmax)
    z = 0.2                                                  # generation-wide draw, shared by both children
    out = {"tau": tau, "tau_g": tau_g}
    parents = {"P1": ([0, 1], 2.0), "P2": ([0, 1, 2], 2.0)}
    log = print if verbose else (lambda *a, **k: None)
    log(f"tau = 1/sqrt(2 sqrt(kmax)) = {tau:.4f}, tau' = 1/sqrt(2 kmax) = {tau_g:.4f}, shared z = {z}")
    for name, (S, sg) in parents.items():
        ft = score(S)
        out[name] = (ft.f, ft.ms, ft.pen, ft.n.tolist())
        log(f"{name} = {show(S)}, sigma = {sg}: MS = {ft.ms:.5f}, Pen = {ft.pen:.5f}, sizes = {ft.n.tolist()}, "
            f"f = {ft.f:.5f}")
    # child of P1: xi = -0.3 -> sigma'; structural draw 0.7 >= 0.2 -> displacement of n_swap = floor(sigma') medoids
    s1 = 2.0 * math.exp(tau_g * z + tau * -0.3)
    n_swap = min(2, max(1, math.floor(s1)))
    r = max(1, math.ceil(abs(0.3) * s1))
    log(f"C1: sigma' = 2 exp({tau_g:.4f} * {z} + {tau:.4f} * -0.3) = {s1:.4f}; u = 0.70 >= p_struct -> displacement "
        f"of n_swap = max(1, floor({s1:.4f})) = {n_swap} medoid; the draw picks x2; |z| = 0.3 -> "
        f"r = ceil(0.3 * {s1:.4f}) = {r}")
    log("    neighbours of x2 along the graph: x2 (0), x1 (1), x4 (10), x5 (10); members skipped -> x4")
    C1 = [0, 2]
    ft = score(C1)
    out["C1"] = (ft.f, ft.ms, ft.pen, ft.n.tolist(), s1, r, n_swap)
    log(f"C1 = {show(C1)}: MS = {ft.ms:.5f}, Pen = {ft.pen:.5f}, sizes = {ft.n.tolist()}, f = {ft.f:.5f}")
    # child of P2: xi = -0.4 ; structural draw 0.1 < 0.2 -> structural; k = kmax -> death of the smallest cluster
    s2 = 2.0 * math.exp(tau_g * z + tau * -0.4)
    log(f"C2: sigma' = 2 exp({tau_g:.4f} * {z} + {tau:.4f} * -0.4) = {s2:.4f}; u = 0.10 < p_struct -> structural; k = kmax, so death: "
        f"the smallest cluster of P2 is that of x1 (size {out['P2'][3][0]}) -> remove x1")
    C2 = [1, 2]
    ft = score(C2)
    out["C2"] = (ft.f, ft.ms, ft.pen, ft.n.tolist(), s2)
    log(f"C2 = {show(C2)}: MS = {ft.ms:.5f}, Pen = {ft.pen:.5f}, sizes = {ft.n.tolist()}, f = {ft.f:.5f}")
    # (mu + mu) tournament, q = 2, opponents fixed
    F = {"P1": out["P1"][0], "P2": out["P2"][0], "C1": out["C1"][0], "C2": out["C2"][0]}
    opp = {"P1": ["C1", "P2"], "P2": ["P1", "C2"], "C1": ["P1", "P2"], "C2": ["C1", "P1"]}
    wins = {a: sum(F[a] <= F[b] for b in opp[a]) for a in F}
    keep = sorted(F, key=lambda a: (-wins[a], F[a]))[:2]
    out["wins"], out["survivors"] = wins, keep
    log(f"tournament wins (q = 2): {wins} -> survivors {keep}; best = {keep[0]} with f = {F[keep[0]]:.5f}")
    return out


if __name__ == "__main__":
    walkthrough()
