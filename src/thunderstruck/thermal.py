"""Transient thermal budget of a start pulse (TS-THERM-05/06, HW-10). Lumped and adiabatic: upper bounds for the
heatsink, nothing about the resistor winding (that needs the resistor datasheet, HW-03/O-26)."""

import math

from .params import CapacitorSource, Heatsink


def adiabatic_rise(energy: float, hs: Heatsink = Heatsink()) -> float:
    """Mean heatsink temperature rise (K) if no heat leaves during the pulse."""
    return energy / hs.c_th


def diffusion_length(t: float, alpha: float) -> float:
    """Characteristic heat penetration depth (m) in time t: how far the pulse heat spreads from a resistor."""
    return math.sqrt(alpha * t)


def capacitor_pulse(v0: float, v_end: float, src: CapacitorSource, r_load: float, r_other: float = 0.0) -> dict:
    """RC discharge of the HiCap into a resistive load, until its *terminal* voltage reaches v_end.

    r_load: the resistor bank; r_other: switches, shunts, cabling outside the capacitor. ESR is inside the capacitor.
    """
    r_ext = r_load + r_other
    r_tot = r_ext + src.esr
    v_c_end = v_end * r_tot / r_ext  # internal voltage when the terminals reach v_end
    tau = r_tot * src.c
    e_out = 0.5 * src.c * (v0**2 - v_c_end**2)
    return {
        "i0": v0 / r_tot,
        "tau": tau,
        "t_end": tau * math.log(v0 / v_c_end),
        "energy": e_out,
        "e_load": e_out * r_load / r_tot,
    }


def min_pulse_interval(e_pulse: float, p_cool: float) -> float:
    """Shortest repetition period (s) at which the average stays within the continuous cooling capacity."""
    return e_pulse / p_cool
