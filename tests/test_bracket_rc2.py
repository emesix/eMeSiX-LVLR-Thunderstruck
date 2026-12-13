"""Printed assembly bracket for the RC2 resistor pair (HW-010 §11): fit, clamping path, reproducible sources."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
B = importlib.import_module("bracket_rc2")
M = importlib.import_module("mech_rev_a")


def test_pair_geometry_from_the_measurements():
    width = 2 * B.M.LIP_W + 2 * B.BODY_W
    assert width == pytest.approx(B.M.PAIR_W)  # 6 + 15 + 15 + 6 = 42 (MEASURED 41.99)
    at_lips = (B.M.PAIR_W - B.SQUEEZE) - B.SQUEEZE
    assert at_lips == pytest.approx(41.7)  # side walls press the outer lip edges inward: the pair becomes one


def test_bracket_is_never_in_the_clamping_path():
    """Metal screw heads sit on the metal lips: the frame stays clear of the heads and of the heatsink plane."""
    assert B.sleeve_clear_of_screw_heads() == pytest.approx(0.9)
    assert B.LIFT > 0 and B.LIP_T + B.LIFT > B.LIP_T  # side walls hover over the lips, never press on them
    assert all(B.Y_OUT <= -B.GAP_END and y > B.SLEEVE + B.SCREW_HEAD_D / 2 for _, y in B.lip_holes()[::2])


def test_lug_slots_and_inserts():
    assert B.M.PROFILE_CENTRES == (13.5, 28.5)  # slots on the lug axis
    arch_top = B.LUG_Z + B.LUG_SLOT / 2
    insert_bottom = B.Z_PCB - B.INSERT_DEPTH
    assert insert_bottom - arch_top == pytest.approx(13.2)  # inserts sit above the slot arches, in solid material
    board_z = B.Z_PCB
    assert board_z == pytest.approx(27.7)  # underside of the power board above the heatsink


def test_drill_jig_matches_the_pair_template():
    expected = sorted(
        (x, round(y - M.WIRE_STUB, 6))
        for x in (M.HOLE_FROM_LIP_EDGE, M.PAIR_W - M.HOLE_FROM_LIP_EDGE)
        for y in (M.WIRE_STUB + M.HOLE_FROM_BODY_END, M.WIRE_STUB + M.BODY_L - M.HOLE_FROM_BODY_END)
    )
    assert sorted((x, round(y, 6)) for x, y in B.lip_holes()) == expected


def test_committed_scad_matches_the_generator():
    for name, fn in B.SOURCES.items():
        assert (B.OUT / name).read_text() == fn()


def test_power_board_length_follows_the_measured_leads():
    hole_y, slot = B.M.LUG_HOLE_FROM_BODY_END, B.LUG_SLOT
    assert hole_y == pytest.approx(9.75)  # 12.5 lead, hole in the middle of the 5.5 flat
    assert slot == pytest.approx(3.0)
    assert B.power_board_length() == pytest.approx(87.5)  # 42 x 87.5, RC1 was 50 x 107
    assert B.Y_OUT > -(B.M.LUG_HOLE_FROM_BODY_END - B.M.LUG_FLAT_L / 2)  # flat part and pad lie outside the frame


def test_neck_decouples_the_pcb_platform():
    """Clamp -> narrow neck -> platform: ~12x less heat path, and the neck bends along the pair."""
    assert B.neck_ratio() == pytest.approx(30 / 354, abs=1e-3)  # 12 x 2.5 against 35.4 x 10 mm
    assert B.NECK_T < B.NECK_W / 4  # flexible along y, stiff across x
    assert 0 < B.SQUEEZE < B.CLR  # light interference at the bottom presses the two bodies together


def test_one_frame_rails_clear_the_lip_screws():
    """Vincent 13-12: the bracket itself joins both ends, not the PCB. Rails run outside the lip edges."""
    rail_inner = -B.CLR
    nearest_head = B.M.HOLE_FROM_LIP_EDGE - B.SCREW_HEAD_D / 2
    assert nearest_head - rail_inner == pytest.approx(0.35)  # screw heads clear of the rails
    width = B.X1 - B.X0
    assert width == pytest.approx(47.4)  # 42 + 2 x 2.7: rails stay within the heatsink width (VERIFY)
    assert "mirror([0, 1, 0]) clamp()" in B.frame_scad()  # both clamps and the rails are one solid
