#!/usr/bin/env python3
"""LC200 LOAD/BYPASS by a 4 mm banana bridge (HW-013). Three power terminals per module, chosen with the power off.

A = J101 (PWR_A), B = J102 (PWR_B), L = J107 (RES_LO). Elements: R (pair, 0.6 Ohm) between A and L, SW (back-to-back
FETs + shunt) between L and B. A dual banana bridge shorts two terminals that sit exactly one bridge pitch apart.
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))
from thunderstruck.params import Bank, Switch  # noqa: E402
from thunderstruck.protection import SMCJ26CA_DATASHEET, clamp_point_covers  # noqa: E402

BRIDGE_PITCH = 19.05  # VERIFY: measure the bridge in hand (common 4 mm dual-plug spacing is 0.75")
PITCH_TOL = 0.5  # a pair is bridgeable only within this tolerance (PROPOSED)
TERMINALS = {  # board coordinates (HW-013 §9, placement search 14-12): A/B along the right edge, bridge vertical
    "A": (43.0, 30.0),  # PWR_A, controller SYS side: 3D keepout island (option (a))
    "B": (43.0, 30.0 + BRIDGE_PITCH),  # PWR_B, next to the Q102 pocket; controller cell side
    "L": (25.0, 76.5),  # RES_LO strip between the wire pads (moved out to x 16 / 34); controller edge notch
}
ELEMENTS = {"R": ("A", "L"), "SW": ("L", "B")}
# HW-012 board-to-board columns: pin 1 in board coordinates, rows along +y, same on both boards (power: TSW header,
# controller: BCS bottom-entry socket over the same hole pattern). Nudged 0.1/0.65 mm from the b2b_fit result so
# both courtyards clear each other and Q101 after the 6 mm stage shift (HW-013 §9).
B2B = {"A": (2.4, 42.0), "B": (8.6, 44.5)}


def bridgeable() -> set:
    names = sorted(TERMINALS)
    return {
        frozenset((a, b))
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if abs(math.dist(TERMINALS[a], TERMINALS[b]) - BRIDGE_PITCH) <= PITCH_TOL
    }


def topology(bridge, t_in, t_out):
    """What sits between t_in and t_out: 'series', 'parallel', a single element name, 'open' or 'short'."""
    node = {t: t for t in TERMINALS}
    if bridge:
        a, b = sorted(bridge)
        node[b] = node[a]
    n_in, n_out = node[t_in], node[t_out]
    if n_in == n_out:
        return "short"
    live = {e: (node[x], node[y]) for e, (x, y) in ELEMENTS.items() if node[x] != node[y]}  # shorted ones drop out
    direct = [e for e, ends in live.items() if set(ends) == {n_in, n_out}]
    if len(direct) == 2:
        return "parallel"
    if len(direct) == 1:
        return direct[0]
    mids = {m for e, ends in live.items() for m in ends if m not in (n_in, n_out)}
    for m in mids:
        if all(any(set(ends) == {end, m} for ends in live.values()) for end in (n_in, n_out)):
            return "series"
    return "open"


# --- Vincent 14-12: voltage across the open switch in BYPASS -------------------------------------------------------
R_TOL = 0.05  # REQ resistor tolerance (ADR-0007: -5 % gives the max current; +5 % the max voltage here)
TVS_VRWM = 26.0  # VERIFIED SMCJ26CA stand-off voltage (datasheet, research-2026-12-09)
FET_VDS = 80.0  # VERIFIED IPT012N08N5 V_DS (datasheet, lc200_design note)


def open_switch_voltage(i_chain: float, v_src: float) -> float:
    """STEADY-STATE bound only, for a voltage-limited source (<= 16 V DC / 22.6 V peak): R cannot carry more than the
    source voltage. Not a transient bound: inductive, current-forced or regenerative sources can push the terminals
    above the source EMF during commutation. The transient bound is TVS + stray inductance + FET rating (measured,
    qualification)."""
    return min(v_src, i_chain * Bank().r_bank * (1 + R_TOL))


def max_current_with_one_resistor(v_src: float = Bank().v_dc_max) -> float:
    """Highest current through a chain with at least one resistor inserted: one pair at its -5 % limit."""
    return v_src / (Bank().r_bank * (1 - R_TOL))


def precheck_current_bound(v_src_max: float, r_cal: float, u_r: float, tcr: float, dt_max: float, u_v: float) -> float:
    """Worst-case chain current the precheck must assume (Vincent 14-12): highest source voltage during the run plus its
    measurement uncertainty, over the lowest R that calibration uncertainty and temperature allow. All inputs come from
    calibration and datasheets (VERIFY); |tcr| is used because the sign is not yet known."""
    return v_src_max * (1 + u_v) / (r_cal * (1 - u_r) * (1 - abs(tcr) * dt_max))


def steady_power_in_r(v_src: float = Bank().v_dc_max) -> float:
    """Steady-state dissipation in one inserted pair at the -5 % limit; NOT the fault energy of an inductive source."""
    return v_src**2 / (Bank().r_bank * (1 - R_TOL))


def clamp_inside_fet_rating(i_peak: float) -> bool:
    return clamp_point_covers(SMCJ26CA_DATASHEET, i_peak) and SMCJ26CA_DATASHEET.v_clamp < FET_VDS


# --- power tower (brass M6 hex standoff) ------------------------------------------------------------------------------
RHO_BRASS = 7.0e-8  # ASSUME ohm*m, CuZn39Pb3 order of magnitude (alloy of the chosen standoff: VERIFY)
HEX_AF = 10.0  # VERIFY mm, common M6 standoff
BORE = 6.0  # ASSUME mm, conservative: treat the M6 thread as a 6 mm through bore
TOWER_L = 10.0  # REQ = stack_study board gap (HW-014, GO Vincent 15-12); was 20.0 (Vincent 14-12)
THREAD_MIN = 4.0  # ASSUME M6 engagement per side in the brass tower: 4 full threads at pitch 1.0 (VERIFY torque test)
THREAD_STOP = 0.5  # ASSUME free space between the bolt end and the socket stud inside the tower


def tower_thread_per_side(length: float = TOWER_L) -> float:
    """M6 engagement per side of a through-tapped F/F tower: bolt from below, socket stud from above."""
    return (length - THREAD_STOP) / 2


def tower_resistance() -> float:
    area = (math.sqrt(3) / 2 * HEX_AF**2 - math.pi * (BORE / 2) ** 2) * 1e-6
    return RHO_BRASS * TOWER_L * 1e-3 / area


# --- cable-length simulator (user 14-12) ------------------------------------------------------------------------------
RHO_CU = 1.72e-8  # ASSUME ohm*m, annealed copper at 20 C (IACS)


def bypass_on_resistance(hot: bool) -> float:
    """BYPASS with the FETs on: two RDS(on) + shunt, in parallel with R (R barely matters)."""
    sw = Switch()
    r_sw = 2 * (sw.rds_hot_max if hot else sw.rds_cold_min) + sw.r_shunt
    return 1 / (1 / r_sw + 1 / Bank().r_bank)


def cable_loop_m(r: float, mm2: float = 25.0) -> float:
    """Loop length (out + back) of copper cable with this resistance."""
    return r * mm2 * 1e-6 / RHO_CU


# --- controller isolation barrier (layout_rc2_ctrl, PROPOSED) ---------------------------------------------------------
BARRIER_Y = 37.0  # SYS side is y < BARRIER_Y on the controller
BARRIER_GAP = 4.0  # REQ CA-IS374x creepage; cell potential must keep this from SYS copper
SOCKET_COLLAR_D = 12.0  # ASSUME mm, collar of a >= 30 A 4 mm socket (O-21): the collar sits in the controller hole


def sys_side_terminals() -> set:
    """Terminals whose controller hole plus creepage reaches into the SYS side: they need a cell island there."""
    reach = SOCKET_COLLAR_D / 2 + 0.5 + BARRIER_GAP
    return {t for t, (_, y) in TERMINALS.items() if y - reach < BARRIER_Y - BARRIER_GAP / 2}
