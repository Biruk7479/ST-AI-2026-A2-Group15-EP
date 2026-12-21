"""Pins every number of the DM-EP toy walkthrough (paper Sec. 3.7) to the real fitness code."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from walkthrough_ep import walkthrough  # noqa: E402


def test_walkthrough_numbers():
    w = walkthrough(verbose=False)
    assert w["tau"] == pytest.approx(0.5373, abs=1e-4) and w["tau_g"] == pytest.approx(0.4082, abs=1e-4)
    assert w["P1"][0] == pytest.approx(-0.41600, abs=1e-5) and w["P1"][3] == [4, 2]
    assert w["P2"][0] == pytest.approx(-0.69900, abs=1e-5) and w["P2"][2] == pytest.approx(1 / 6)
    assert w["C1"][0] == pytest.approx(-0.89933, abs=1e-5) and w["C1"][5] == 1 and w["C1"][6] == 1
    assert w["C1"][4] == pytest.approx(1.8470, abs=1e-4) and w["C2"][4] == pytest.approx(1.7504, abs=1e-4)
    assert w["C2"][0] == pytest.approx(-0.91600, abs=1e-5) and w["C2"][3] == [3, 3]
    assert w["survivors"] == ["C2", "C1"]
