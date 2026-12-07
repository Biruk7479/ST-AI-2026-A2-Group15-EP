"""Common result type for the clustering baselines (DESIGN.md section 9, Task 4b). No labels, no yaml.

Every baseline is a function  run_<name>(Z, ..., seed) -> MethodResult  that gets the z-scored data Z (the same
embedding SDPS and gate G1 use) and NEVER the ground-truth labels. Labels are used later, by the runner, to score.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np


@dataclass(frozen=True, eq=False)
class MethodResult:
    method: str                              # e.g. "kmeanspp_true_k"
    labels: np.ndarray                       # (N,) int cluster id per point
    k: int                                   # number of clusters found
    seconds: float                           # wall time of the whole run (all k tried, if k is selected)
    medoids: Optional[np.ndarray] = None     # data indices of the representatives; None for centroid methods
    evaluations: Optional[int] = None        # objective evaluations, None if not applicable
    best_so_far: Optional[np.ndarray] = None # per-generation best fitness, None if not applicable
    config: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)  # method-specific logs (e.g. silhouette by k)