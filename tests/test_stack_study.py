"""Architecture study A/B/C (HW-009, ADR-0015 proposal): partition of the real RC1 netlist, interface, cost."""

import importlib
import sys
from pathlib import Path

import pytest

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
S = importlib.import_module("stack_study")
D = importlib.import_module("lc200_design")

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


def test_rc2_stack_fits_the_70_mm_housing():
    h, margin = S.stack_height()
    assert h == pytest.approx(60.5) and margin == pytest.approx(9.5)  # bracket v5, 20 mm towers, SATA (ASSUME)
    assert S.free_above_fets() == pytest.approx(38.8)  # heatsink room if the controller stays off the FETs


def test_bottom_entry_pins_reach_into_the_socket():  # HW-012
    e = {k: S.b2b_engagement(v) for k, v in S.TSW_POST.items()}
    assert e["-19"] == pytest.approx(1.77)  # too short
    assert e["-20"] == pytest.approx(6.85)  # 20 mm gap: inside the 7.37 mm socket body, tip 0.52 mm below its top
    assert S.BCS_BODY - e["-20"] == pytest.approx(0.52)
    assert e["-21"] > S.BCS_BODY  # would stick out of the top of the socket
    assert S.b2b_engagement(S.TSW_POST["-20"], gap=20.5) == pytest.approx(6.35)  # +0.5 mm
    assert S.b2b_engagement(S.TSW_POST["-20"], gap=19.5) == pytest.approx(7.35)  # -0.5 mm: flush, so the gap
    # must come from the metal tower (tight length tolerance), not from printed parts
    assert S.b2b_tip_offset() == pytest.approx(0.905, abs=0.001)  # 2 deg sway on a 25.9 mm post: needs a guide


def test_rc2_cost_for_15_plus_15_boards():
    assert [round(x) for x in S.rc2_cost()] == [363, 481]
