"""Architecture study A/B/C (HW-009, ADR-0015 proposal): partition of the real RC1 netlist, interface, cost."""

import importlib
import sys
from pathlib import Path

import pytest

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
S = importlib.import_module("stack_study")
D = importlib.import_module("lc200_design")
MR = importlib.import_module("mech_rev_a")
BR = importlib.import_module("bracket_rc2")
CM = importlib.import_module("config_modes")

FAST_OR_KELVIN = {"GATE", "GATE_H", "GATE_L", "SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N", "I_FAST", "OC_N"}
FAST_OR_KELVIN |= {"TH_HI", "TH_LO", "GATE_EN", "VS_A", "VS_B", "VS_DA"}


def _nets(variant, *boards):
    return S.interface(variant).get(frozenset(boards), set())


def test_b_keeps_gate_kelvin_and_trip_on_the_power_board():
    nets = _nets("B", S.POWER, S.CTRL)
    assert len(nets) == 19 and S.pin_budget(nets) == 25  # 2 x 13 header
    assert not nets & FAST_OR_KELVIN
    assert not nets & {"SYS_GND", "AUX24", "AUX24_MOD", "RS485_A", "RS485_B"}  # no SYS domain on the power board


def test_b_power_board_is_safe_without_the_controller():
    """Every net entering the power board from above has its fail-safe termination on the power board."""
    part = S.partition("B")

    def on_power(ref):
        return part[ref] == S.POWER

    pull = {p.ref: p for p in D.PARTS if p.ref in ("R512", "R511", "C505", "R510")}
    assert all(on_power(r) for r in pull)
    assert set(pull["R512"].pins.values()) == {"GATE_CMD", "ISO_DGND"}  # GATE_CMD pulled low: gate off
    assert set(pull["R511"].pins.values()) == {"3V3_ISO", "FAULT_CLR_N"}  # /CLR pulled high: latch stays set
    assert set(pull["C505"].pins.values()) == {"HB_ISO", "HB_AC"}  # AC-coupled: a static level is no heartbeat
    assert part["U101"] == S.POWER and part["PS401"] == S.CTRL  # no controller -> no 12V_ISO -> driver UVLO


def test_c_middle_board_is_nearly_empty_and_moves_bus_sense_over_a_header():
    parts = S.board_parts_cost("C")
    assert parts[S.ANALOG][0] < 0.10  # USD/board: everything of value is tied to VREF / I_FAST
    assert _nets("C", S.ANALOG, S.POWER) & {"VS_A", "VS_B", "VS_DA"}  # Kelvin bus sense would cross (ADR-0009 #4)


def test_cost_order_and_respin_saving():
    a, b, c = (S.variant_cost(v) for v in "ABC")
    assert a[0] < b[0] < c[0] and a[1] < b[1] < c[1]
    assert [round(x) for x in a] == [326, 386] and [round(x) for x in b] == [355, 457]
    ra = S.respin_cost("A", S.POWER)
    rb_ctrl, rb_pow = S.respin_cost("B", S.CTRL), S.respin_cost("B", S.POWER)
    assert [round(x) for x in ra] == [317, 373]
    assert [round(x) for x in rb_ctrl] == [123, 161]  # a controller-side fault: about half a monolithic respin
    assert [round(x) for x in rb_pow] == [236, 291]  # a power-side fault: still ~75 % of it
    n_ext = sum(n for _, n in S.board_parts_cost("B").values())
    assert n_ext == S.board_parts_cost("A")[S.POWER][1] + 1  # TPS70933 on both boards


def test_rc2_stack_height_after_the_fit_check():  # HW-014
    h, margin = S.stack_height()
    assert h == pytest.approx(52.5) and margin == pytest.approx(17.5)  # 10 mm gap, PS401 12 mm (ASSUME) on top
    assert h - S.TARGET_HEIGHT == pytest.approx(2.5)  # ~50: PS401 decides; with a part <= 10 mm high it is 50.5
    assert S.stack_height(gap=20.0)[0] == pytest.approx(62.5)  # the old 20 mm stack, PS401 counted
    assert S.ABOVE_CONTROLLER["PS401"][0] == MR.NO_MODEL_BODY["PS401"]
    assert "b2b_socket" not in S.ABOVE_CONTROLLER  # HW-016 F-1: the socket hangs under the controller
    assert S.free_above_fets() == pytest.approx(7.7)  # the controller lies over the FETs (same 50 x 82.5 outline)


def test_fit_check_explains_the_measured_height():  # HW-014 §1
    e = S.fit_explanation(BR.CEIL_PRELOAD)
    assert e["nominal"] == pytest.approx(62.5)  # mock-up top = PS401 block
    assert e["budget_error"] == pytest.approx(2.0)  # the old 60.5 counted the SATA plug, not PS401
    assert e["preload"] == pytest.approx(0.2)  # loose frame: the ceiling preload is not taken up
    assert e["rest"] == pytest.approx(0.23, abs=0.005)  # left for FDM tolerance of three stacked prints


def test_gap_is_the_smallest_standard_length_that_works():  # HW-014 §3
    lim = S.gap_limits(CM.THREAD_MIN, CM.THREAD_STOP)
    assert lim["parts"] == pytest.approx(4.71)  # RS101 3.0 + controller bottom 0.71 + 1.0 margin
    assert lim["isolation"] == pytest.approx(5.75)  # 1.75 under the SYS side + 4.0 through the air
    assert lim["tower_thread"] == pytest.approx(8.5)  # 2 x 4 mm M6 thread + 0.5 stop: rules out 8 mm
    assert S.smallest_standard_gap(lim) == S.HEIGHT["board_gap"][0] == 10.0


def test_bottom_entry_pins_reach_into_the_socket():  # HW-012, HW-014 §3
    assert S.b2b_engagement(S.TSW_POST["-20"], gap=20.0) == pytest.approx(6.85)  # the accepted 20 mm design
    assert S.tsw_post_target() == pytest.approx(15.91)  # same 6.85 mm insertion at the 10 mm gap
    lo, hi = S.tsw_post_window()
    assert (lo, hi) == (pytest.approx(13.56), pytest.approx(15.93))
    assert lo <= S.tsw_post_target() <= hi
    fits = [k for k, c in S.TSW_POST.items() if lo <= c <= hi]
    assert fits == ["-17"]  # HW-016 §2 (TSW print rev DN, C = 0.620"): the only lead style in the window
    assert S.b2b_engagement(S.TSW_POST["-17"]) == pytest.approx(6.69)  # nominal insertion at the 10 mm gap
    assert S.b2b_engagement(S.TSW_POST["-17"], gap=10.5) == pytest.approx(6.19)  # +0.5 mm, >= 4.0 (ASSUME min)
    assert S.b2b_engagement(S.tsw_post_target(), gap=10.5) == pytest.approx(6.35)  # +0.5 mm
    assert S.b2b_engagement(S.tsw_post_target(), gap=9.5) == pytest.approx(7.35)  # -0.5 mm: just inside 7.37
    assert S.b2b_tip_offset() == pytest.approx(0.556, abs=0.001)  # shorter post, less sway than 0.905 at 20 mm


def test_low_profile_socket_under_the_controller():  # HW-016 F-1: CES-1xx-01 + TSW-1xx-07, gap 10 +- 0.5
    lo, hi = S.CES_INSERTION
    assert S.ces_insertion() == pytest.approx(3.46)
    assert S.ces_insertion(gap=10.5) == pytest.approx(2.96) and S.ces_insertion(gap=10.5) >= lo  # 0.34 above min
    assert S.ces_insertion(gap=9.5) == pytest.approx(3.96) and S.ces_insertion(gap=9.5) <= hi  # 0.10 before bottoming
    assert S.ces_air(gap=9.5) == pytest.approx(1.88) and S.ces_air(gap=9.5) >= S.B2B_AIR_MIN  # face above TSW body


def test_rc2_cost_for_15_plus_15_boards():
    assert [round(x) for x in S.rc2_cost()] == [363, 481]
