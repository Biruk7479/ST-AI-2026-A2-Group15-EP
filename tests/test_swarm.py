"""DESIGN.md 4.8-4.14, C11-C16: evaluation budget, config, unit behaviour, RNG stream, ablation switches."""
from pathlib import Path

import numpy as np
import pytest
import yaml
from sklearn.datasets import make_moons

from dmep import swarm
from dmep.fitness import FitnessConfig, fitness
from dmep.pool import precompute
from dmep.swarm import SwarmConfig, n_evaluations, run_swarm, swap_mutation, update_agent

from .test_defaults import EXPECTED

YAML = Path(__file__).resolve().parents[1] / "experiments" / "configs" / "default.yaml"
X, _ = make_moons(n_samples=300, noise=0.05, random_state=0)
PRE = precompute(X)
CFG = FitnessConfig.from_N(len(X))
M = PRE.T.shape[0]


@pytest.fixture
def count_fitness(monkeypatch):
    """Counts every call swarm.py makes to fitness (independent of the run's own counter)."""
    calls = []
    real = swarm.fitness

    def wrapped(T, S, cfg):
        calls.append(1)
        return real(T, S, cfg)
    monkeypatch.setattr(swarm, "fitness", wrapped)
    return calls


# ---- C11: budget -------------------------------------------------------------------------------
def test_default_budget_is_3030_not_3000():
    assert n_evaluations(SwarmConfig()) == 30 * 101 == 3030


@pytest.mark.parametrize("scfg", [
    SwarmConfig(P=5, Tmax=7, p_mut=0.0),
    SwarmConfig(P=5, Tmax=7, p_mut=1.0),                 # every agent swaps and decodes twice: still one fitness call
    SwarmConfig(P=5, Tmax=7, gumbel_decode=True),
    SwarmConfig(P=1, Tmax=3),
])
def test_budget_is_exact_for_any_mutation_outcome(count_fitness, scfg):
    r = run_swarm(PRE.T, CFG, scfg, 0)
    assert len(count_fitness) == r.evaluations == n_evaluations(scfg) == scfg.P * (scfg.Tmax + 1)


def test_default_run_makes_exactly_3030_fitness_calls(count_fitness):
    r = run_swarm(PRE.T, CFG, SwarmConfig(), 0)
    assert len(count_fitness) == r.evaluations == 3030


# ---- C14: logs and result ----------------------------------------------------------------------
def test_logs_and_result_are_consistent():
    sc = SwarmConfig(P=8, Tmax=15)
    r = run_swarm(PRE.T, CFG, sc, 2)
    for arr in (r.best_so_far, r.mean_f, r.gbest_k):
        assert arr.shape == (sc.Tmax + 1,)
    assert (np.diff(r.best_so_far) <= 0).all() and r.best_so_far[-1] == r.f
    assert np.isfinite(r.mean_f).all() and (r.mean_f >= r.best_so_far - 1e-12).all()
    assert r.gbest_k[-1] == r.k == r.S.size and CFG.kmin <= r.k <= min(CFG.kmax, M)
    assert r.S.tolist() == sorted(set(r.S.tolist())) and r.S.min() >= 0 and r.S.max() < M
    assert fitness(PRE.T, r.S, CFG) == r.f                  # the stored f is the exact fitness of the stored set
    assert r.config == sc.to_dict()


# ---- C16: config -------------------------------------------------------------------------------
def test_swarm_config_equals_frozen_yaml_block():
    block = yaml.safe_load(YAML.read_text())["swarm"]
    cfg = SwarmConfig.from_dict(block)
    assert {k: getattr(cfg, k) for k in block} == EXPECTED["swarm"]
    assert cfg == SwarmConfig()                              # dataclass defaults equal the yaml
    assert not (cfg.gumbel_decode or cfg.birth_death or cfg.swap_refine)
    assert set(cfg.to_dict()) == set(block) | {"gumbel_decode", "birth_death", "swap_refine"}


def test_swarm_config_rejects_unknown_keys():
    with pytest.raises(ValueError):
        SwarmConfig.from_dict({"P": 30, "typo_key": 1})


@pytest.mark.parametrize("flag", ["birth_death", "swap_refine"])
def test_deferred_ablations_raise(flag):
    with pytest.raises(NotImplementedError):
        run_swarm(PRE.T, CFG, SwarmConfig(**{flag: True}), 0)


# ---- C13/C12: the RNG stream does not depend on outcomes -----------------------------------------
def _final_rng_state(monkeypatch, scfg, seed=5):
    holder = {}
    real = np.random.default_rng

    def spy(s):
        holder["g"] = real(s)
        return holder["g"]
    monkeypatch.setattr(np.random, "default_rng", spy)
    run_swarm(PRE.T, CFG, scfg, seed)
    return holder["g"].bit_generator.state


def test_rng_consumption_is_independent_of_mutation_outcome(monkeypatch):
    states = [_final_rng_state(monkeypatch, SwarmConfig(P=6, Tmax=9, p_mut=p)) for p in (0.0, 0.1, 1.0)]
    assert states[0] == states[1] == states[2]


def test_gumbel_draws_only_under_v4(monkeypatch):
    plain = _final_rng_state(monkeypatch, SwarmConfig(P=6, Tmax=9))
    v4 = _final_rng_state(monkeypatch, SwarmConfig(P=6, Tmax=9, gumbel_decode=True))
    assert plain != v4


# ---- update_agent / swap_mutation units ----------------------------------------------------------
def test_update_clips_v_u_and_kappa_but_not_nu():
    sc = SwarmConfig(c1=100.0, c2=100.0)
    ones = np.ones(4)
    u_new, v_new, kappa_new, nu_new = update_agent(
        np.array([0.0, 5.5, -5.5, 0.0]), np.zeros(4), 2.0, 0.0, ones, 30, ones, 30,
        1.0, ones, ones, 1.0, 1.0, sc, 2, 3)
    assert (np.abs(v_new) <= sc.vmax + 1e-12).all() and v_new[0] == pytest.approx(sc.vmax)
    assert u_new[1] == pytest.approx(sc.umax) and u_new[2] == pytest.approx(-3.5)   # -5.5 + 2.0
    assert kappa_new == 3.0                                                         # clipped to kmax
    assert nu_new == pytest.approx(100 * 28 + 100 * 28)                             # nu itself is not clipped


def test_swap_mutation_swaps_exactly_one_member():
    u = np.array([3.0, 2.0, 1.0, 0.0])
    S = np.array([0, 1])
    out, swapped = swap_mutation(u, S, 0.05, 0.0, 0.99, 0.1)       # s = S[0] = 0, c = non-members[1] = 3
    assert swapped and out.tolist() == [0.0, 2.0, 1.0, 3.0] and u.tolist() == [3.0, 2.0, 1.0, 0.0]
    out2, _ = swap_mutation(u, S, 0.05, 0.999, 0.0, 0.1)           # s = S[1] = 1, c = non-members[0] = 2
    assert out2.tolist() == [3.0, 1.0, 2.0, 0.0]


@pytest.mark.parametrize("w_mut,p_mut,expect", [(0.7, 0.1, False), (0.0, 0.0, False), (0.5, 1.0, True)])
def test_swap_mutation_trigger_rule(w_mut, p_mut, expect):
    u = np.array([3.0, 2.0, 1.0, 0.0])
    assert swap_mutation(u, np.array([0, 1]), w_mut, 0.5, 0.5, p_mut)[1] is expect


def test_swap_mutation_no_swap_when_every_point_is_a_member():
    u = np.array([3.0, 2.0, 1.0])
    out, swapped = swap_mutation(u, np.array([0, 1, 2]), 0.0, 0.5, 0.5, 1.0)
    assert not swapped and out is u