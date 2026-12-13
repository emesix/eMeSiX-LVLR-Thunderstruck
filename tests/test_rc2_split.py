"""RC2 step 1 (HW-010 §9, ADR-0015 B): the RC1 netlist split into a power board and a controller board."""

import importlib
import sys
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
D = importlib.import_module("lc200_design")
R = importlib.import_module("lc200_rc2")
S = importlib.import_module("stack_study")

POWER, CTRL = R.boards()
FAST_OR_KELVIN = {"GATE", "GATE_H", "GATE_L", "SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N", "I_FAST", "OC_N"}
FAST_OR_KELVIN |= {"TH_HI", "TH_LO", "GATE_EN", "VS_A", "VS_B", "VS_DA"}


def _nets(board):
    return set(board.nets())


def test_every_rc1_part_is_on_exactly_one_board():
    pw = {p.ref for p in POWER.PARTS} - {"J701"}
    ct = {p.ref for p in CTRL.PARTS} - {"J702"}
    assert not pw & ct
    rc1 = {p.ref for p in D.PARTS}
    assert pw | ct == rc1 - {"J301", "J302"} | {"J303", "C304", "R307"}  # step 1b: SATA bus, RA-001 R8, DNP C


def test_the_only_shared_nets_go_through_the_stack_connector():
    shared = _nets(POWER) & _nets(CTRL)
    pinout = {n for n in R.STACK_PINOUT.values() if n}
    assert shared == pinout
    assert pinout == S.interface("B")[frozenset({S.POWER, S.CTRL})]  # the 19 nets of HW-009 §4
    assert not pinout & FAST_OR_KELVIN


def test_power_board_has_no_sys_domain():
    assert not _nets(POWER) & D.SYS_NETS
    pw_barrier, ct_barrier = POWER.BARRIER_PARTS, CTRL.BARRIER_PARTS
    assert not pw_barrier
    assert ct_barrier == {"U301", "PS401"}
    for ref in ("U101", "U201", "U202", "U501", "U502", "U503", "U401", "RS101"):  # whole trip chain + measurement
        assert ref in {p.ref for p in POWER.PARTS}


def test_reversed_ribbon_plug_starves_the_gate_driver():
    """A plug crimped the wrong way round maps pin n to 27 - n: 12V_ISO must then meet an unconnected pin."""
    pins = R.STACK_PINOUT
    assert len(pins) == 26
    for n, net in pins.items():
        if net == "12V_ISO":
            assert pins[str(27 - int(n))] is None
    grounds = [n for n, net in pins.items() if net == "ISO_DGND"]
    assert len(grounds) == 7 and pins["25"] == "ISO_DGND"  # ground at 2 mirrors onto ground at 25


def test_safety_terminations_of_incoming_nets_stay_on_the_power_board():
    refs = {p.ref: p for p in POWER.PARTS}
    assert set(refs["R512"].pins.values()) == {"GATE_CMD", "ISO_DGND"}  # gate command pulled low
    assert set(refs["R511"].pins.values()) == {"3V3_ISO", "FAULT_CLR_N"}  # latch not cleared
    assert set(refs["C505"].pins.values()) == {"HB_ISO", "HB_AC"}  # AC-coupled heartbeat
