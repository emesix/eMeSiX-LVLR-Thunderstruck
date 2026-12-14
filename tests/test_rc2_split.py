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
    pw = {p.ref for p in POWER.PARTS} - {"J701A", "J701B"}
    ct = {p.ref for p in CTRL.PARTS} - {"J702A", "J702B"}
    assert not pw & ct
    rc1 = {p.ref for p in D.PARTS}
    assert rc1 - {"J301", "J302"} <= pw | ct  # every RC1 part survives except the IDC daisy (SATA bus)
    added_ct = {"J303", "C304", "R307", "R408", "U403", "J603", "TH601", "R603", "C604", "R605", "C605"}
    added_ct |= {f"TP{n}" for n in (301, 302, 303, 304, 305, 306, 410, 411, 412, 413, 414, 415)}
    added_pw = {f"R{n}" for n in range(520, 528)} | {"C527", "D502", "R529", "R530", "C509", "J107", "R104", "C103"}
    added_pw |= {"R105", "R106", "R107", "R407", "TP102", "TP103", "TP104", "TP105", "TP106", "TP203"}
    added_pw |= {"TP403", "TP404", "TP405", "TP406"} | {f"TP{n}" for n in range(504, 513)}
    assert ct - rc1 == added_ct and pw - rc1 == added_pw  # step 1b + HW-008, nothing else


def test_the_only_shared_nets_go_through_the_stack_connector():
    shared = _nets(POWER) & _nets(CTRL)
    pinout = {n for n in R.STACK_PINOUT.values() if n}
    assert shared == pinout
    logical = {next((k for k, v in R.MCU_SIDE.items() if v == n), n) for n in pinout}
    assert logical == S.interface("B")[frozenset({S.POWER, S.CTRL})]  # the 19 nets of HW-009 §4
    assert not pinout & FAST_OR_KELVIN


def test_power_board_has_no_sys_domain():
    assert not _nets(POWER) & D.SYS_NETS
    pw_barrier, ct_barrier = POWER.BARRIER_PARTS, CTRL.BARRIER_PARTS
    assert not pw_barrier
    assert ct_barrier == {"U301", "PS401"}
    for ref in ("U101", "U201", "U202", "U501", "U502", "U503", "U401", "RS101"):  # whole trip chain + measurement
        assert ref in {p.ref for p in POWER.PARTS}


def test_board_to_board_pinout():  # HW-012: 2x7 + 2x6, straight through
    pins = R.STACK_PINOUT
    assert len(pins) == 26 and [len(r) for r in R.STACK_SPLIT.values()] == [14, 12]
    assert len([n for n, net in pins.items() if net == "ISO_DGND"]) == 7
    pw = {p.ref: p for p in POWER.PARTS}
    ct = {p.ref: p for p in CTRL.PARTS}
    for half in "AB":
        assert pw["J701" + half].pins == ct["J702" + half].pins  # pin n meets pin n


def _neighbours(n: int, size: int) -> set:
    """Pins next to pin n in a 2-row header (odd row / even row), including diagonals."""
    col, row = (n - 1) // 2, (n - 1) % 2
    out = set()
    for dc in (-1, 0, 1):
        for dr in (-1, 0, 1):
            c, r = col + dc, row + dr
            if (dc or dr) and 0 <= r <= 1 and 0 <= c < size // 2:
                out.add(2 * c + r + 1)
    return out


def test_3v3_is_not_next_to_gate_cmd():  # RA-002 m2
    pin = {net: int(n) for n, net in R.STACK_PINOUT.items() if net}
    assert pin["GATE_CMD_MCU"] not in _neighbours(pin["3V3_ISO"], 14)
    assert pin["12V_ISO"] not in _neighbours(pin["3V3_ISO"], 14)


def test_safety_terminations_of_incoming_nets_stay_on_the_power_board():
    refs = {p.ref: p for p in POWER.PARTS}
    assert set(refs["R512"].pins.values()) == {"GATE_CMD", "ISO_DGND"}  # gate command pulled low
    assert set(refs["R511"].pins.values()) == {"3V3_ISO", "FAULT_CLR_N"}  # latch not cleared
    assert set(refs["C505"].pins.values()) == {"HB_ISO", "HB_AC"}  # AC-coupled heartbeat
