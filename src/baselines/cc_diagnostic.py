"""Connected components of the kNN graph as a clustering (DESIGN.md section 9: diagnostic, not a competitor).

It shows how much of a dataset is solved by graph connectivity alone: on Tier 1 moons and circles the components
already give ARI 1.0, so those sets cannot separate SDPS from this trivial baseline. Deterministic: no seed.
"""
from __future__ import annotations

import time

import numpy as np

from dmep.graph import components

from .common import MethodResult


def run_components(G) -> MethodResult:
    """Label every point by its connected component of the kNN graph G (scipy csgraph). O(N K)."""
    t0 = time.perf_counter()
    n, lab = components(G)
    return MethodResult("cc_diagnostic", lab.astype(np.int64), int(n), time.perf_counter() - t0,
                        config={"deterministic": True})