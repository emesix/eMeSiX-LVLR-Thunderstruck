"""LC200 RC2 power copper: 28 A necks measured on the filled board (HW-015 §3, RA-002 M4)."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
CR = importlib.import_module("copper_rc2")


@pytest.fixture(scope="module")
def tree():
    return CR.parse(CR.PCB.read_text())


def test_ipc2221_fit_matches_hw004():  # HW-004: 28 A, dT 20 K, 1 oz outer -> 19.5 mm
    assert pytest.approx(28.0, rel=0.01) == CR.ipc2221_current(19.5, 35e-6)
    assert CR.ipc2221_current(10.0, 35e-6, external=False) == pytest.approx(CR.ipc2221_current(10.0, 35e-6) / 2)


def test_cut_width_of_a_square_with_a_slit_hole():
    sq = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert pytest.approx(10.0) == CR.cut_width([sq], (-1, 5), (11, 5))
    assert pytest.approx(4.0) == CR.cut_width([sq], (6, 5), (12, 5))
    # fractured hole 4..6 (KiCad style: outer, slit in, hole reversed, slit out)
    holed = [(0, 0), (10, 0), (10, 10), (5, 10), (5, 6), (6, 6), (6, 4), (4, 4), (4, 6), (5, 6), (5, 10), (0, 10)]
    assert pytest.approx(8.0) == CR.cut_width([holed], (-1, 5), (11, 5))


def test_every_28a_neck_carries_its_current_with_the_proposed_stack(tree):
    if not any(x[0] == "segment" for x in tree if isinstance(x, list) and x):
        pytest.skip("power board not routed: necks are only meaningful after routing and fill")
    for name, i, widths, cap in CR.necks(tree, CR.STACK):
        assert cap >= i, (name, widths, cap)


def test_default_stack_is_not_enough():  # documents why 2oz/1oz is proposed (HW-015 §3)
    outer, inner = CR.STACKS["1oz/0.5oz"]
    assert 2 * CR.ipc2221_current(4.8, outer) + 2 * CR.ipc2221_current(4.8, inner, external=False) < CR.I_CELL


def test_via_barrel_resistance():  # 0.4 mm drill, 20 um plating, 1.6 mm: rho L / (pi (d + t) t)
    assert pytest.approx(1.044e-3, rel=0.01) == CR.via_resistance(0.4e-3)
