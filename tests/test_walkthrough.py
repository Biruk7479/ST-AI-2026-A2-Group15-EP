"""DESIGN.md section 8: walkthrough_check.py must reproduce the document, and sdps must agree with it."""
import contextlib
import io
import itertools
import runpy
from pathlib import Path

import numpy as np
import pytest

from dmep.decode import decode
from dmep.fitness import FitnessConfig, fitness, fitness_terms
from dmep.swarm import SwarmConfig, mask_of, omega_at, sigmoid, swap_mutation, update_agent

SCRIPT = Path(__file__).resolve().parents[1] / "walkthrough_check.py"
TOY = FitnessConfig(kmin=2, kmax=3, n_min=2, lam=1.0, eps=1e-3)
ZERO_PI = np.zeros(4)      # the toy omits tie-break priorities
TOY_SC = SwarmConfig(P=2, Tmax=10)   # section 8: Tmax=10, omega 0.9 -> 0.4, c1=c2=1.5, vmax=2, umax=6, p_mut=0.1


@pytest.fixture(scope="module")
def walk():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        g = runpy.run_path(str(SCRIPT))
    return g, buf.getvalue()


def test_script_reproduces_section8_iteration(walk):
    g, out = walk
    a1, a2 = g["agents"]
    # Agent 2 (the informative one), section 8
    assert np.allclose(a2["v"], [0.775, -0.722, 0.477, -0.597], atol=6e-4)
    assert np.allclose(a2["u"], [0.475, -0.122, 1.377, -1.297], atol=6e-4)
    assert a2["nu"] == pytest.approx(-0.9) and a2["kappa"] == pytest.approx(2.1)
    assert a2["pb"] == [0, 2] and a2["pbk"] == 2 and a2["pbf"] == pytest.approx(-0.89933, abs=5e-6)
    # Agent 1, for completeness
    assert np.allclose(a1["v"], [0.372, -0.453, 0.575, -0.524], atol=6e-4)
    assert np.allclose(a1["u"], [1.172, -0.953, 0.875, -1.524], atol=6e-4)
    assert a1["nu"] == pytest.approx(0.0) and a1["kappa"] == pytest.approx(2.0)
    assert a1["pb"] == [0, 2] and a1["pbf"] == pytest.approx(-0.89933, abs=5e-6)
    # gbest unchanged, exactly one pbest update (agent 2), no gbest update
    assert g["gb"] == [0, 2] and g["gbf"] == pytest.approx(-0.89933, abs=5e-6)
    assert out.count("pbest updated") == 1 and "gbest updated" not in out


def test_script_initial_fitnesses_match_section8(walk):
    g, _ = walk
    # t=0 fitness of the two initial sets, recomputed with the script's own function
    assert g["fitness"]([0, 2])[0] == pytest.approx(-0.89933, abs=5e-6)
    assert g["fitness"]([0, 1, 2])[0] == pytest.approx(-0.69900, abs=5e-6)
    assert g["fitness"]([1, 3])[0] == pytest.approx(-0.93267, abs=5e-6)


def test_sdps_fitness_equals_script_on_every_subset(walk):
    g, _ = walk
    T = np.asarray(g["Tt"], dtype=np.float32)
    for k in (2, 3):
        for S in itertools.combinations(range(4), k):
            f0, ms0, pen0, n0 = g["fitness"](list(S))
            r = fitness_terms(T, S, TOY)
            assert r.f == pytest.approx(f0, abs=1e-12)
            assert r.ms == pytest.approx(ms0, abs=1e-12) and r.pen == pytest.approx(pen0, abs=1e-12)
            assert r.n.tolist() == list(n0)


def test_sdps_decode_reproduces_section8_sets():
    # t=0: Agent 1 -> {c1,c3}; Agent 2 (kappa=3) -> {c1,c2,c3}
    assert decode(np.array([0.8, -0.5, 0.3, -1.0]), 2.0, ZERO_PI, 2, 3).tolist() == [0, 2]
    assert decode(np.array([-0.3, 0.6, 0.9, -0.7]), 3.0, ZERO_PI, 2, 3).tolist() == [0, 1, 2]
    # t=1: Agent 2 after the update, kappa = 2.1 -> k = 2, top-2 of u_2 are c3 (1.377), c1 (0.475)
    assert decode(np.array([0.475, -0.122, 1.377, -1.297]), 2.1, ZERO_PI, 2, 3).tolist() == [0, 2]
    # Agent 1 after the update
    assert decode(np.array([1.172, -0.953, 0.875, -1.524]), 2.0, ZERO_PI, 2, 3).tolist() == [0, 2]


def test_sdps_decode_equals_script_decode(walk):
    g, _ = walk
    rng = np.random.default_rng(0)
    for _ in range(300):
        u = rng.uniform(-6, 6, 4)
        kappa = rng.uniform(2, 3)
        assert decode(u, kappa, ZERO_PI, 2, 3).tolist() == g["decode"](u, kappa)


# ---- the swarm update lines of section 8, computed with the real swarm.py functions ------------------
DRAWS = [   # (r1, r2, s1, s2) of Agent 1 and Agent 2, as printed in section 8 / walkthrough_check.py
    (np.array([.5, .2, .8, .4]), np.array([.3, .6, .1, .9]), 0.4, 0.7),
    (np.array([.7, .1, .5, .9]), np.array([.2, .8, .6, .3]), 0.5, 0.6),
]
W_MUT = 0.7        # section 8: "draw 0.7 > p_mut = 0.1", so no swap; w_s, w_c are then irrelevant


def toy_generation(g):
    """One generation (t=1) of Algorithm 4 on the toy, using the real update_agent / swap_mutation /
    decode / fitness. Same body as run_swarm's inner loop, with the section 8 random draws injected."""
    T = np.asarray(g["Tt"], dtype=np.float32)
    U = [np.array([0.8, -0.5, 0.3, -1.0]), np.array([-0.3, 0.6, 0.9, -0.7])]
    V, KAP, NU = [np.zeros(4), np.zeros(4)], [2.0, 3.0], [0.0, 0.0]
    XP, KP, FP = [], [], []
    for i in range(2):                                               # t = 0
        S = decode(U[i], KAP[i], ZERO_PI, TOY.kmin, TOY.kmax)
        XP.append(mask_of(S, 4)); KP.append(S.size); FP.append(fitness(T, S, TOY))
    j = int(np.argmin(FP))
    XG, kg, fg = XP[j].copy(), KP[j], FP[j]
    t0 = dict(S1=[0, 2], S2=[0, 1, 2], f=list(FP), XG=XG.copy(), kg=kg, fg=fg)
    om = omega_at(1, TOY_SC)
    out = dict(t0=t0, omega=om, per_agent=[])
    for i, (r1, r2, s1, s2) in enumerate(DRAWS):
        sg = sigmoid(U[i])
        cog = TOY_SC.c1 * r1 * (XP[i] - sg)
        soc = TOY_SC.c2 * r2 * (XG - sg)
        U[i], V[i], KAP[i], NU[i] = update_agent(U[i], V[i], KAP[i], NU[i], XP[i], KP[i], XG, kg,
                                                  om, r1, r2, s1, s2, TOY_SC, TOY.kmin, TOY.kmax)
        S = decode(U[i], KAP[i], ZERO_PI, TOY.kmin, TOY.kmax)
        U[i], swapped = swap_mutation(U[i], S, W_MUT, 0.0, 0.0, TOY_SC.p_mut)
        f = fitness(T, S, TOY)
        pb_upd, gb_upd = f < FP[i], f < fg
        if pb_upd:
            XP[i], KP[i], FP[i] = mask_of(S, 4), S.size, f
        if gb_upd:
            XG, kg, fg = mask_of(S, 4), S.size, f
        out["per_agent"].append(dict(sg=sg, cog=cog, soc=soc, v=V[i], u=U[i], nu=NU[i], kappa=KAP[i],
                                     S=S.tolist(), f=f, swapped=swapped, pb_upd=pb_upd, gb_upd=gb_upd))
    out["gb"], out["gbf"] = np.flatnonzero(XG).tolist(), fg
    return out


def test_swarm_omega_at_t1_is_085():
    assert omega_at(1, TOY_SC) == pytest.approx(0.85, abs=1e-12)


def test_swarm_update_reproduces_section8_numbers(walk):
    g, _ = walk
    r = toy_generation(g)
    # t=0 state
    assert r["t0"]["f"] == pytest.approx([-0.89933, -0.69900], abs=5e-6)
    assert r["t0"]["XG"].tolist() == [1, 0, 1, 0] and r["t0"]["kg"] == 2
    a1, a2 = r["per_agent"]
    # Agent 2: sigmoid, cognitive and social terms, v, u, nu, kappa, set, f
    assert np.allclose(a2["sg"], [0.4256, 0.6457, 0.7109, 0.3318], atol=6e-5)
    assert np.allclose(a2["cog"], [0.603, 0.053, 0.217, -0.448], atol=6e-4)
    assert np.allclose(a2["soc"], [0.172, -0.775, 0.260, -0.149], atol=6e-4)
    assert np.allclose(a2["v"], [0.775, -0.722, 0.477, -0.597], atol=6e-4)
    assert np.allclose(a2["u"], [0.475, -0.122, 1.377, -1.297], atol=6e-4)
    assert a2["nu"] == pytest.approx(-0.9) and a2["kappa"] == pytest.approx(2.1)
    assert not a2["swapped"] and a2["S"] == [0, 2] and a2["f"] == pytest.approx(-0.89933, abs=5e-6)
    assert a2["pb_upd"] and not a2["gb_upd"]               # strict-improvement rule: tie with gbest keeps gbest
    # Agent 1
    assert np.allclose(a1["v"], [0.372, -0.453, 0.575, -0.524], atol=6e-4)
    assert np.allclose(a1["u"], [1.172, -0.953, 0.875, -1.524], atol=6e-4)
    assert a1["nu"] == pytest.approx(0.0) and a1["kappa"] == pytest.approx(2.0)
    assert not a1["swapped"] and a1["S"] == [0, 2] and not a1["pb_upd"] and not a1["gb_upd"]
    # gbest unchanged
    assert r["gb"] == [0, 2] and r["gbf"] == pytest.approx(-0.89933, abs=5e-6)


def test_swarm_update_equals_walkthrough_script_to_machine_precision(walk):
    g, _ = walk
    r = toy_generation(g)
    for mine, theirs in zip(r["per_agent"], g["agents"]):
        assert np.allclose(mine["v"], theirs["v"], atol=1e-12, rtol=0)
        assert np.allclose(mine["u"], theirs["u"], atol=1e-12, rtol=0)
        assert mine["nu"] == pytest.approx(theirs["nu"], abs=1e-12)
        assert mine["kappa"] == pytest.approx(theirs["kappa"], abs=1e-12)
        if mine["pb_upd"]:
            assert theirs["pbf"] == pytest.approx(mine["f"], abs=1e-12)
    assert r["gb"] == g["gb"] and r["gbf"] == pytest.approx(g["gbf"], abs=1e-12)
    assert [a["pb_upd"] for a in r["per_agent"]] == [False, True]


def test_swarm_mutation_not_triggered_in_section8():
    u = np.array([0.475, -0.122, 1.377, -1.297])
    out, swapped = swap_mutation(u, np.array([0, 2]), W_MUT, 0.3, 0.3, TOY_SC.p_mut)
    assert not swapped and out is u