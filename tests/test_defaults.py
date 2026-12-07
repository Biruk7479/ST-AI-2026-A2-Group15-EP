"""experiments/configs/default.yaml must equal the frozen defaults of DESIGN.md 4.14.

Changing a default is a gate amendment: it needs an entry in DESIGN.md section 15 AND a deliberate edit of
the expected values below. This test makes an accidental edit impossible to miss.
"""
from pathlib import Path

import yaml

YAML = Path(__file__).resolve().parents[1] / "experiments" / "configs" / "default.yaml"

EXPECTED = {
    "graph": {"K": 10, "p": 2.0},
    "pool": {"m": "auto", "drop_pct": 15.0},
    "fitness": {"kmin": 2, "lam": 1.0, "eps": 0.001},
    "swarm": {"P": 30, "Tmax": 100, "omega_max": 0.9, "omega_min": 0.4, "c1": 1.5, "c2": 1.5,
              "vmax": 2.0, "umax": 6.0, "p_mut": 0.1, "tau0": 1.0},
    "ep": {"mu": 30, "G": 100, "q": 10, "p_struct": 0.2, "sigma_init": 2.0, "sigma_min": 1.0},
}


def test_default_yaml_equals_frozen_defaults():
    assert yaml.safe_load(YAML.read_text()) == EXPECTED