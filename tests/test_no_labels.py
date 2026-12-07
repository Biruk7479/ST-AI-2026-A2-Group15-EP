"""DESIGN.md section 13 / rule 1: labels are for evaluation only.

AST check that the optimisation modules take no label-like argument and import nothing
label-related. `swarm` is checked as soon as src/dmep/swarm.py exists (Task 3).
"""
import ast
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "dmep"
MODULES = ["graph", "pool", "fitness", "decode", "swarm", "ep"]

# argument names that would smuggle ground truth in
LABEL_ARG = re.compile(r"^(y|y_.*|.*_y|labels?|.*_labels?|labels?_.*|target.*|truth|ground.*|gt|gt_.*|true_.*|classes|class_.*)$", re.I)
# names that must not appear anywhere in the code
LABEL_NAMES = {"adjusted_rand_score", "normalized_mutual_info_score", "y_true", "labels_true", "ground_truth", "ari", "nmi"}
# whitelist of imports; anything else (sklearn.metrics, sklearn.cluster, sdps.data, sdps.metrics, pandas ...) fails
ALLOWED_TOP = {"__future__", "math", "time", "dataclasses", "typing", "numpy", "scipy", "collections", "itertools", "functools"}
ALLOWED_PREFIX = ("sklearn.neighbors",)
ALLOWED_SDPS = {"graph", "pool", "fitness", "decode", "swarm", "ep"}


def find_violations(source: str) -> list[str]:
    tree = ast.parse(source)
    bad: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = node.args
            for arg in a.posonlyargs + a.args + a.kwonlyargs + [x for x in (a.vararg, a.kwarg) if x]:
                if LABEL_ARG.match(arg.arg):
                    bad.append(f"label-like argument '{arg.arg}' (line {node.lineno})")
        elif isinstance(node, ast.Import):
            for al in node.names:
                if not _import_ok(al.name):
                    bad.append(f"import {al.name} (line {node.lineno})")
        elif isinstance(node, ast.ImportFrom):
            mod = ("." * node.level) + (node.module or "")
            if node.level:                                   # relative: from .graph import ... / from . import x
                names = [node.module] if node.module else [al.name for al in node.names]
                if not all(n in ALLOWED_SDPS for n in names):
                    bad.append(f"relative import {mod} (line {node.lineno})")
            elif not _import_ok(node.module or ""):
                bad.append(f"from {mod} import ... (line {node.lineno})")
        elif isinstance(node, ast.Name) and node.id in LABEL_NAMES:
            bad.append(f"name '{node.id}' (line {node.lineno})")
        elif isinstance(node, ast.Attribute) and node.attr in LABEL_NAMES:
            bad.append(f"attribute '{node.attr}' (line {node.lineno})")
    return bad


def _import_ok(name: str) -> bool:
    top = name.split(".")[0]
    if name.startswith(ALLOWED_PREFIX):
        return True
    if top == "dmep":
        parts = name.split(".")
        return len(parts) == 2 and parts[1] in ALLOWED_SDPS
    return top in ALLOWED_TOP


@pytest.mark.parametrize("module", MODULES)
def test_module_has_no_label_access(module):
    path = SRC / f"{module}.py"
    if not path.exists():
        pytest.fail(f"{path} is missing")
    assert find_violations(path.read_text()) == []


# ---- the checker itself must not be vacuous ------------------------------------------------
@pytest.mark.parametrize("snippet", [
    "def f(T, S, y): return 0",
    "def f(T, S, *, labels=None): return 0",
    "def f(T, true_labels): return 0",
    "g = lambda x, y_true: x",
    "import sklearn.metrics",
    "from sklearn.metrics import adjusted_rand_score",
    "from sklearn.cluster import KMeans",
    "from dmep.data import load_uci",
    "from .metrics import ari",
    "import pandas as pd",
    "x = adjusted_rand_score(a, b)",
])
def test_checker_catches_violations(snippet):
    assert find_violations(snippet) != []


@pytest.mark.parametrize("snippet", [
    "import numpy as np\nfrom scipy.sparse.csgraph import dijkstra\nfrom sklearn.neighbors import NearestNeighbors",
    "from .graph import build_graph\nfrom . import fitness",
    "def f(T, S, cfg, rng): return 0",
])
def test_checker_accepts_clean_code(snippet):
    assert find_violations(snippet) == []