"""Current-limited precharge and diagnosis path, separate discharge path (ADR-0013, HW-003 §5).

Proposal (sync 13-12-2026). The 47 ohm / 10 W pair is the *DC calculation example* from the sync brief, not a
component selection. The path sits downstream of the mechanical isolation switch, in parallel with the MSP feed
stage only: it can never bridge the isolation switch (galvanic isolation stays mechanical).
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class PrechargePath:
    r: float = 47.0  # ASSUME calculation example (sync brief), not a selection (D-07)
    p_rated: float = 10.0  # ASSUME calculation example, continuous rating on an unspecified heatsink
    e_pulse_rated: float | None = None  # VERIFY pulse energy rating of the chosen part; None until a part is chosen


EXAMPLE = PrechargePath()


def short_circuit_current(v: float, path: PrechargePath = EXAMPLE) -> float:
    """Downstream short (or a bank that is fully ON): the path alone limits the current."""
    return v / path.r


def short_circuit_power(v_rms: float, path: PrechargePath = EXAMPLE) -> float:
    return v_rms**2 / path.r


def continuous_short_ok(v_rms: float, path: PrechargePath = EXAMPLE) -> bool:
    """Can the resistor sit across the full source voltage indefinitely (fault: downstream short, MSP stays off)?"""
    return short_circuit_power(v_rms, path) <= path.p_rated


def min_resistance_for(v_rms: float, p_rated: float) -> float:
    """Smallest R that survives a permanent downstream short at v_rms with rating p_rated (DC or AC RMS)."""
    return v_rms**2 / p_rated


def charge_tau(c: float, path: PrechargePath = EXAMPLE) -> float:
    return path.r * c


def charge_energy_in_resistor(c: float, v: float) -> float:
    """Charging C from 0 to V through any resistor dissipates 0.5*C*V^2 in that resistor."""
    return 0.5 * c * v**2


def time_to_fraction(c: float, fraction: float, path: PrechargePath = EXAMPLE) -> float:
    return -charge_tau(c, path) * math.log(1 - fraction)


def downstream_voltage(v: float, r_down: float, path: PrechargePath = EXAMPLE) -> float:
    """Steady state: what the MSP output sense sees with the precharge path ON and the MSP stages OFF."""
    return v * r_down / (path.r + r_down)


def classify_downstream(v: float, v_down: float, r_bank_expected: float, path: PrechargePath = EXAMPLE) -> str:
    """Pre-arm downstream check from the precharge divider: 'short', 'expected' or 'open/high'.

    Thresholds at half / double the expected divider voltage (ASSUME; to be set from measured tolerances).
    """
    v_exp = downstream_voltage(v, r_bank_expected, path)
    if v_down < 0.5 * v_exp:
        return "short"
    if v_down > 2.0 * v_exp:
        return "open/high"
    return "expected"


def bypass_share_when_msp_closed(r_stage: float, path: PrechargePath = EXAMPLE) -> float:
    """Fraction of the load current that still flows through the precharge path once the feed stage is closed."""
    return r_stage / (r_stage + path.r)


def discharge(c: float, v: float, r_dis: float) -> dict:
    """Separate discharge path for deliberately added capacitance (CAPACITIVE/FILTER mode, ADR-0014)."""
    tau = r_dis * c
    return {"tau": tau, "energy": 0.5 * c * v**2, "p_peak": v**2 / r_dis, "t_to_1v": tau * math.log(max(v, 1.0))}
