"""HW-013: LOAD/BYPASS selected by one 4 mm banana bridge; the switch can never be bridged."""

import importlib
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
M = importlib.import_module("config_modes")
R = importlib.import_module("lc200_rc2")
POWER = {p.ref: p for p in R.boards()[0].PARTS}


def test_three_power_terminals_on_the_right_nets():
    assert {r: POWER[r].pins["1"] for r in ("J101", "J102", "J107")} == {
        "J101": "PWR_A",
        "J102": "PWR_B",
        "J107": "RES_LO",
    }
    assert POWER["J107"].footprint == POWER["J101"].footprint


def test_load_is_resistor_and_switch_in_series():
    assert M.topology(None, "A", "B") == "series"


def test_bypass_puts_the_switch_across_the_resistor():
    assert M.topology(frozenset("AB"), "A", "L") == "parallel"
    assert M.topology(frozenset("AB"), "B", "L") == "parallel"  # input on either stacked socket


def test_only_the_bypass_pair_is_bridgeable():
    assert M.bridgeable() == {frozenset("AB")}
    assert M.topology(frozenset("BL"), "A", "B") == "R"  # what a B-L bridge would do: local trip defeated
    assert math.dist(M.TERMINALS["B"], M.TERMINALS["L"]) > M.BRIDGE_PITCH + 10  # geometrically impossible


def test_no_wiring_shorts_the_module_without_a_bridge():
    assert {M.topology(None, a, b) for a, b in (("A", "L"), ("L", "B"))} == {"R", "SW"}


def test_open_switch_in_bypass_stays_inside_the_module_rating():  # audit 14-12: the 25.4 A rule was wrong
    v_peak = M.Bank().v_ac_rms_max * math.sqrt(2)  # 22.6 V
    assert M.open_switch_voltage(28.0, M.Bank().v_dc_max) == pytest.approx(16.0)  # R cannot exceed the source
    assert M.open_switch_voltage(20.0, 16.0) == pytest.approx(12.6)
    assert M.open_switch_voltage(28.0, v_peak) < M.TVS_VRWM  # TVS stays off, also at the AC peak
    assert M.clamp_inside_fet_rating(28.0)  # V_C 42.1 V validated up to 35.7 A, below 80 V
    assert not M.clamp_inside_fet_rating(39.6)  # peak case: V_C not validated there (existing HDA-002 rule)


def test_one_inserted_resistor_is_not_exactly_28_a():  # audit 2 (14-12): the precheck must use measured R and V
    assert M.max_current_with_one_resistor() == pytest.approx(28.07, abs=0.01)  # 16 V / 0.57 Ohm > 28.0 A
    assert M.max_current_with_one_resistor() > 28.0
    assert M.steady_power_in_r() == pytest.approx(449.1, abs=0.1)  # steady state, voltage-limited source only


def test_precheck_bound_includes_uncertainty_and_tcr():  # Vincent 14-12: no false certainty around 28.0 A
    exact = M.precheck_current_bound(16.0, 0.6, 0.0, 0.0, 0.0, 0.0)
    assert exact == pytest.approx(16.0 / 0.6)
    worse = M.precheck_current_bound(16.0, 0.6, 0.01, 200e-6, 100.0, 0.005)  # illustrative inputs, not part data
    assert worse == pytest.approx(16.0 * 1.005 / (0.6 * 0.99 * 0.98))
    assert worse > exact


def test_a_and_b_need_a_cell_island_on_the_controller_sys_side():  # audit 14-12, open for the re-placement
    assert M.sys_side_terminals() == {"A"}  # B now fully on the cell side (placement 14-12)


def test_tower_drops_little():
    r = M.tower_resistance()
    assert r == pytest.approx(12.0e-6, rel=0.02)  # 10 mm tower (HW-014); 24 uOhm at 20 mm
    assert 28.0**2 * r < 0.02  # < 20 mW at 28 A; contact faces dominate (VERIFY, F-05)


def test_bypass_module_is_a_few_metres_of_cable():
    assert M.cable_loop_m(M.bypass_on_resistance(hot=False)) == pytest.approx(2.8, abs=0.1)
    assert M.cable_loop_m(M.bypass_on_resistance(hot=True)) == pytest.approx(12.2, abs=0.1)  # RDS limit 4 mOhm


def test_short_tower_keeps_enough_m6_thread():  # HW-014 §3
    import stack_study as S

    assert S.HEIGHT["board_gap"][0] == M.TOWER_L
    assert M.tower_thread_per_side() == pytest.approx(4.75)  # 10 mm: bolt below, socket above
    assert M.tower_thread_per_side() >= M.THREAD_MIN
    assert M.tower_thread_per_side(8.0) < M.THREAD_MIN  # 8 mm leaves 3.75 mm per side
