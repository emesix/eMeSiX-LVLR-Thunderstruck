"""Residual current monitoring (RCM) versus insulation monitoring (IMD) in a floating ELV system (ADR-0012).

Residual current = the part of the feed current that does not come back through the return conductor. It needs a
*closed* path to somewhere else. With the floating, monitored CHASSIS (O-24) and a floating DUT, a single insulation
fault closes no path, so an RCM sees nothing; the IMD (TS-SAFE-02) does. Neither is a certified RCD.
"""

import math

from .safety import Condition, fault_path


def residual_after_frame_fault(
    n_parallel: int,
    n_series: int,
    cell: int,
    cond: Condition,
    location: str = "A",
    fets_on: frozenset[int] | None = None,
) -> str:
    """What an RCM around feed + return would see after one frame fault, with the bank conducting.

    fets_on: the conducting cells; default all cells ON (the docstring's case; A2-06 found the old code used all OFF).

    'none'      : no closed path -> no residual current (the floating case; only the IMD sees the fault)
    'limited'   : a resistor-limited path through the frame -> residual current of the order of V/R
    'bolted'    : a path without resistor -> kA residual; the MSP stage in that pole must interrupt (HW-003)
    """
    if fets_on is None:
        fets_on = frozenset(range(n_parallel * n_series))
    p = fault_path(n_parallel, n_series, cell, cond, location=location, fets_on=fets_on)
    return {"none": "none", "resistor-limited": "limited", "bolted": "bolted"}[p]


def capacitive_leakage(v_rms: float, f: float, c_stray: float) -> float:
    """AC residual current through stray/Y capacitance to CHASSIS (only flows if CHASSIS has a return path)."""
    return 2 * math.pi * f * c_stray * v_rms


def required_rejection(i_detect: float, i_primary: float) -> float:
    """Relative error (position sensitivity, core asymmetry) allowed to resolve i_detect at i_primary."""
    return i_detect / i_primary


def dynamic_range_db(i_detect: float, i_primary: float) -> float:
    return 20 * math.log10(i_primary / i_detect)


def two_sensor_difference_error(i_primary: float, gain_mismatch: float) -> float:
    """Residual derived as I_feed - I_return from two absolute sensors: the gain mismatch shows up as false residual.

    That is why a residual of mA at hundreds of A needs ONE core around both conductors (summation), not subtraction.
    """
    return i_primary * gain_mismatch
