"""HW-013: LOAD/BYPASS selected by one 4 mm banana bridge; the switch can never be bridged."""

import importlib
import math
import sys
from pathlib import Path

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
