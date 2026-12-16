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


def test_flanges_are_screwed_down_with_the_resistors():
    """Vincent 13-12: the rail turns 5 mm inward over the lip; the lip screws clamp frame + lip onto the heatsink."""
    assert B.sleeve_clear_of_screw_heads() == pytest.approx(0.9)  # clamp sleeve stays clear of the heads
    margin = B.M.LIP_W - B.FLANGE_W
    assert margin == pytest.approx(1.0)  # flange ends 1 mm before the resistor body
    assert all(x < B.FLANGE_W or x > B.M.PAIR_W - B.FLANGE_W for x, _ in B.lip_holes())  # holes in the flange
    assert all(B.SLEEVE < y < B.M.BODY_L - B.SLEEVE for _, y in B.lip_holes())  # and within the rail length
    assert B.FLANGE_HOLE_D < B.M.LIP_HOLE_D  # flange hole is no larger than the lip hole: centres the frame
    assert B.LIFT > 0  # nothing printed touches the heatsink: the heat path stays metal-to-metal


def test_ceiling_is_preloaded_onto_the_bodies():
    """Ceiling sits 0.2 mm low: tightening the flange screws presses both bodies down at the seam."""
    gap = B.Z_TOP - B.M.PROFILE
    assert gap == pytest.approx(-0.2)


def test_lug_slots_and_inserts():
    assert B.M.PROFILE_CENTRES == (13.5, 28.5)  # slots on the lug axis
    arch_top = B.LUG_Z + B.LUG_SLOT / 2
    insert_bottom = B.Z_PCB - B.INSERT_DEPTH
    assert insert_bottom - arch_top == pytest.approx(12.8)  # inserts sit above the slot arches, in solid material
    board_z = B.Z_PCB
    assert board_z == pytest.approx(27.3)  # underside of the power board above the heatsink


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
    assert B.power_board_length() == pytest.approx(82.5)  # user 13-12: 80..82.5 (was 87.5); RC1 was 50 x 107
    pad = B.wire_pad_from_body()
    assert pad == pytest.approx(7.25)  # 2.5 mm inward of the lead hole: the 2.5 mm2 wire bends in a little
    assert hole_y - pad == pytest.approx(2.5)
    drill_r = 2.5 / 2  # J103..J106 finished hole (HW-002 addendum, PROPOSED)
    assert pad - drill_r >= -B.Y_OUT  # the wire passes just outside the frame end wall (0 mm at 82.5; 80 would hit it)
    assert B.Y_OUT > -(B.M.LUG_HOLE_FROM_BODY_END - B.M.LUG_FLAT_L / 2)  # the flat lug part lies outside the frame


def test_ten_boards_fit_the_heatsink_estimate():  # heatsink ~300 x 170 is VERIFY (HW-001 §2)
    fit = B.heatsink_fit()
    assert fit["middle_across"] == pytest.approx(5.0)  # 2 x 82.5 across ~170: 5 mm, the binding dimension
    assert fit["outer_across"] == pytest.approx(20.0)
    assert fit["along"] == pytest.approx(35.0)
    assert B.heatsink_fit(length=87.5)["middle_across"] < 0  # the old length did not fit end to end


def test_neck_decouples_the_pcb_platform():
    """Clamp -> square neck in the middle -> platform: ~12x less heat path than the full platform."""
    assert B.neck_ratio() == pytest.approx(36 / 420, abs=1e-3)  # 6 x 6 against 42 x 10 mm
    centre = B.PLAT_Y
    assert centre == pytest.approx(B.INSERT_Y)  # neck under the middle of the platform, between the inserts
    assert 0 < B.SQUEEZE < B.CLR  # light interference on the lip edges presses the two bodies together


def test_one_frame_rails_clear_the_lip_screws():
    """Vincent 13-12: the bracket itself joins both ends, not the PCB. Rails run outside the lip edges."""
    rail_inner = -B.CLR
    nearest_head = B.M.HOLE_FROM_LIP_EDGE - B.SCREW_HEAD_D / 2
    assert nearest_head - rail_inner == pytest.approx(0.35)  # screw heads clear of the rails
    width = B.X1 - B.X0
    assert width == pytest.approx(47.4)  # 42 + 2 x 2.7: rails stay within the heatsink width (VERIFY)
    assert "mirror([0, 1, 0]) clamp()" in B.frame_scad()  # both clamps and the rails are one solid


def test_standoff_columns_leave_room_for_the_sata_connector():
    """Both boards stack on the four insert columns (Vincent 13-12: same outline, standoffs through)."""
    x0, x1 = B.INSERT_X
    assert (x0, x1) == (4.0, 38.0)
    assert x1 - x0 - 2 * 3.0 == pytest.approx(28.0)  # free between the standoff keep-outs (r 3 mm)
    assert x0 - B.INSERT_D / 2 - B.PLAT_X[0] == pytest.approx(2.0)  # wall beside the insert


def test_platform_air_windows_keep_the_clamp_and_the_inserts():  # HW-014 §5
    px, _, r, _ = B.tower_pocket()
    for x0, x1, z0, z1 in B.platform_windows():
        assert x1 - x0 > 5.0 and z0 == pytest.approx(B.Z_PLAT)
        assert B.Z_PCB - z1 == pytest.approx(B.AIR_SKIN)  # skin under the PCB
        for xi in B.INSERT_X:  # wall to the heat-set inserts
            assert min(abs(x0 - xi), abs(x1 - xi)) - B.INSERT_D / 2 >= B.AIR_WALL - 1e-9
            assert not x0 < xi < x1
        assert min(abs(x0 - px), abs(x1 - px)) - r >= B.AIR_WALL - 1e-9  # wall to the tower-L pocket
        assert not x0 < px < x1
        assert x1 <= px - B.NECK / 2 or x0 >= px + B.NECK / 2  # the neck (centred like the pocket) stays whole
    assert px == pytest.approx(M.PAIR_W / 2)


def test_channel_flow_areas():  # HW-014 §5
    a = B.flow_areas()
    assert a["across"] == pytest.approx(639.6)  # 12.3 mm free height x 52 mm between the sleeves
    assert a["along_band"] == pytest.approx(144.0)  # 4 mm between ceiling and platform, beside the 6 mm neck
    assert a["along_windows"] == pytest.approx(42.0)  # two 5.25 x 4 windows: +29 % through each clamp end
    assert a["along"] / a["across"] < 0.3  # along the pair the clamp ends stay the bottleneck
