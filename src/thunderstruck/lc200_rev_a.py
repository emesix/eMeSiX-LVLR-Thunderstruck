"""LC200 rev. A schematic values and the calculations behind them (docs/hardware/HW-002-lc200-rev-a.md).

The component values mirror hardware/lc200/kicad/tools/lc200_design.py; tests/test_lc200_rev_a.py checks that
both stay equal. Datasheet values are tagged VERIFY with the note "checked": they were read in the manufacturer
datasheet named in HW-002 and may be used for design decisions (CLAUDE.md), but still need confirmation on the
prototype where marked.
"""

import math
from dataclasses import dataclass

from .params import CurrentSense, Switch
from .protection import gate_turnoff_time


@dataclass(frozen=True)
class RevA:
    v_rail: float = 3.3  # ASSUME TPS70933 nominal output (3V3A)
    # overcurrent window, ladder R501/R502/R503 from 3V3A; VREF = 3V3A/2 (R204/R205)
    r_th_top: float = 4.7e3  # REQ schematic
    r_th_mid: float = 33e3  # REQ schematic
    r_th_bot: float = 4.7e3  # REQ schematic
    # UVLO of the gate supply: R507/R508 divider, R509 hysteresis to the open-collector output pulled up by R505
    r_uv_top: float = 100e3  # REQ schematic
    r_uv_bot: float = 27e3  # REQ schematic
    r_uv_hys: float = 1e6  # REQ schematic
    r_uv_pullup: float = 10e3  # REQ schematic
    # node voltage dividers to VREF (R210/R211 etc.)
    r_div_top: float = 1e6  # REQ schematic
    r_div_bot: float = 51e3  # REQ schematic
    # heartbeat charge pump hold (C506 // R510)
    r_hb: float = 100e3  # REQ schematic
    c_hb: float = 100e-9  # REQ schematic
    # gate drive
    r_on: float = 100.0  # REQ schematic R101
    r_off: float = 2.2  # REQ schematic R102
    r_ol_max: float = 0.75  # VERIFY checked: UCC27511 R_OL max (SLUSAW9F, VDD 4.5 V row; 0.65 at 12 V)
    r_oh_eff: float = 2.7 * 0.65  # VERIFY checked: datasheet sizing rule R_ON(eff) = 2.7 x R_OL
    c_iss: float = 13e-9  # VERIFY checked: IPT012N08N5 typ per FET
    q_gd: float = 37e-9  # VERIFY checked: IPT012N08N5 typ per FET (max 56 nC)
    v_plateau: float = 4.5  # VERIFY checked: IPT012N08N5 typ
    r_g_int: float = 1.6  # VERIFY checked: IPT012N08N5 typ per FET (datasheet rev. 2.4)
    v_gs_rds_spec: float = 6.0  # VERIFY checked: lowest V_GS with an R_DS(on) max in the table (1.7 mOhm)
    # isolated 12 V rail, B2412S-1WR3 (YLPTEC)
    v_iso_nom: float = 12.0  # VERIFY checked
    iso_accuracy: float = 0.15  # VERIFY checked: output voltage accuracy +-15 % (envelope)
    iso_line_reg: float = 0.012  # VERIFY checked: line regulation for +-10 % input
    i_iso_max: float = 84e-3  # VERIFY checked: full-load output current
    min_load_frac: float = 0.10  # VERIFY checked: minimum load 10 %
    r_bleed: float = 2.7e3 / 2  # REQ schematic R401 // R402
    # primary 3.3 V for isolator side A + RS-485
    v_aux: float = 24.0  # REQ O-13
    r_drop: float = 200.0  # REQ schematic R403 + R404 in series
    i_tx: float = 40e-3  # ASSUME SP3485 driving a bus terminated at both ends, plus isolator side A


REV_A = RevA()


def vref(rev: RevA = REV_A) -> float:
    return rev.v_rail / 2


def trip_voltages(rev: RevA = REV_A) -> tuple[float, float]:
    total = rev.r_th_top + rev.r_th_mid + rev.r_th_bot
    return rev.v_rail * (rev.r_th_mid + rev.r_th_bot) / total, rev.v_rail * rev.r_th_bot / total


def trip_currents(rev: RevA = REV_A, cs: CurrentSense = CurrentSense(), sw: Switch = Switch()) -> tuple[float, float]:
    """Overcurrent window referred to the shunt current (ideal INA, no offset)."""
    k = cs.gain * sw.r_shunt
    hi, lo = trip_voltages(rev)
    return (hi - vref(rev)) / k, (lo - vref(rev)) / k


def uvlo_thresholds(rev: RevA = REV_A) -> tuple[float, float]:
    """(rising, falling) 12 V rail level where GATE_EN may / may no longer be released.

    Rising: output low (UVLO active), R509 pulls the node towards 0 V.
    Falling: output released, R509 + R505 pull towards the 3.3 V logic rail.
    """
    v = vref(rev)
    rp = 1 / (1 / rev.r_uv_bot + 1 / rev.r_uv_hys)
    rising = v * (rev.r_uv_top + rp) / rp
    r_up = rev.r_uv_hys + rev.r_uv_pullup
    g = 1 / rev.r_uv_top + 1 / r_up + 1 / rev.r_uv_bot
    falling = (v * g - rev.v_rail / r_up) * rev.r_uv_top
    return rising, falling


def iso_rail_min(rev: RevA = REV_A) -> float:
    return rev.v_iso_nom * (1 - rev.iso_accuracy) * (1 - rev.iso_line_reg)


def divider_pin(v_node: float, rev: RevA = REV_A) -> float:
    k = rev.r_div_bot / (rev.r_div_top + rev.r_div_bot)
    return vref(rev) + (v_node - vref(rev)) * k


def divider_lsb(rev: RevA = REV_A, cs: CurrentSense = CurrentSense()) -> float:
    k = rev.r_div_bot / (rev.r_div_top + rev.r_div_bot)
    return cs.adc_vfs / 2**cs.adc_bits / k


def heartbeat_timeout(v_hold: float, rev: RevA = REV_A) -> float:
    """Time from the last heartbeat edge until the hold node decays below VREF (HB_OK drops)."""
    return rev.r_hb * rev.c_hb * math.log(v_hold / vref(rev))


def gate_on_miller_time(rev: RevA = REV_A, n_fet: int = 2) -> float:
    r = rev.r_on + rev.r_oh_eff + rev.r_g_int / n_fet
    return n_fet * rev.q_gd * r / (rev.v_iso_nom - rev.v_plateau)


def gate_off_time(rev: RevA = REV_A, n_fet: int = 2) -> float:
    return gate_turnoff_time(
        r_gate_off=rev.r_off + rev.r_g_int / n_fet,
        r_sink=rev.r_ol_max,
        c_iss=n_fet * rev.c_iss,
        v_drive=rev.v_iso_nom,
        v_plateau=rev.v_plateau,
        q_gd=n_fet * rev.q_gd,
    )


def bleed_current(v_rail: float, rev: RevA = REV_A) -> float:
    return v_rail / rev.r_bleed


def primary_ldo_dissipation(i: float, rev: RevA = REV_A, v_out: float = 3.3) -> tuple[float, float]:
    """(LDO, each series resistor) dissipation in W at primary current i."""
    v_in = rev.v_aux - i * rev.r_drop
    return (v_in - v_out) * i, i**2 * rev.r_drop / 2
