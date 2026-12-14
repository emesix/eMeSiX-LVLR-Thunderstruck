"""HW-012: where the bottom-entry pin column fits on the 50 x 82.5 boards (b2b_fit.py)."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
F = importlib.import_module("b2b_fit")


def test_one_2x13_does_not_fit_even_with_j102_moved():
    assert F.positions(2, 13, step=0.5) == []
    assert (
        F.positions(2, 13, {k: v for k, v in F.KEEPOUT.items() if k != "J102 M6"}, step=0.5) == []
    )  # PS401 blocks across


def test_split_2x7_plus_2x6_fits_in_the_left_strip():
    span, a, b = F.split_pair(step=0.5)  # 0.25 grid: (2.5, 42.0) and (9.25, 44.5), both lengthwise
    assert a[0] and b[0]
    for (along, x, y), n in ((a, 7), (b, 6)):
        bx = F.body(2, n, x, y, along)
        assert bx[1] >= F.BARRIER + F.HALF  # whole column in the controller cell half
        assert bx[2] <= 13.6 and bx[3] <= 58.6  # left of the ISO_GND pour (x 13.6), above the access ring
