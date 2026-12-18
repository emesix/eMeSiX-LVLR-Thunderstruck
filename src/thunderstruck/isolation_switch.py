"""Condition monitoring of the mechanical isolation switch (HW-005, proposal sync 13-12-2026).

The switch itself is not chosen (D-06). Contact resistances below are a *range to explore*, not part data.
Dual-range Kelvin measurement across the contacts: a sensitive mV range (closed contacts) and a high-voltage range
(open contacts, source present). The measurement network necessarily bridges the open contacts with a high
impedance; the functions below quantify how much, including after a single component fault.
"""

import math
import statistics
from dataclasses import dataclass


@dataclass(frozen=True)
class DualRange:
    mv_fs: float = 0.2  # ASSUME +-200 mV full scale of the sensitive range (bipolar around mid-scale)
    hv_fs: float = 30.0  # ASSUME +-30 V full scale, as the LC200 node dividers (TS-DIAG-02)
    adc_bits: int = 12  # ASSUME same ADC class as the LC200 (STM32 internal)
    thermo_emf: float = 20e-6  # ASSUME V offset from dissimilar-metal junctions + amplifier offset (to measure)

    def lsb(self, fs: float) -> float:
        return 2 * fs / 2**self.adc_bits


RANGES = DualRange()
R_CONTACT_EXPLORE = (50e-6, 200e-6, 500e-6)  # ASSUME ohm: exploration range only, real value = measurement (M-ISW-1)


def contact_drop(i: float, r_c: float) -> float:
    return i * r_c


def contact_dissipation(i_rms: float, r_c: float) -> float:
    return i_rms**2 * r_c


def resistance_resolution(i: float, ranges: DualRange = RANGES) -> float:
    """One LSB of the mV range expressed as contact resistance at current i."""
    return ranges.lsb(ranges.mv_fs) / i


def static_offset_error(i: float, ranges: DualRange = RANGES) -> float:
    """Resistance error of a single-point R = V/I caused by the thermo-EMF/offset term."""
    return ranges.thermo_emf / i


def dynamic_resistance(v1: float, i1: float, v2: float, i2: float) -> float:
    """R = dV/dI from two operating points: a constant offset (thermo-EMF, amplifier) cancels."""
    if i1 == i2:
        raise ValueError("two different currents are needed")
    return (v2 - v1) / (i2 - i1)


def mv_range_saturates(v_across: float, ranges: DualRange = RANGES) -> bool:
    return abs(v_across) > ranges.mv_fs


# --------------------------------------------------------------------------- state recognition
I_STATE_MIN = 1.0  # ASSUME A: defined measuring current through the contact before 'closed' may be concluded


def contact_state(v_across: float, v_source: float, i: float, ranges: DualRange = RANGES) -> str:
    """'closed', 'open', 'no-source' or 'inconclusive' from the dual-range measurement.

    ~0 V across with no current is not 'closed': an open switch with the far side at the same potential (charged C,
    HiCap) reads the same (fourth review PR #4, CA-65). 'closed' needs a defined measuring current.
    """
    if abs(v_source) < 1.0:
        return "no-source"
    if abs(v_across) <= ranges.mv_fs:
        return "closed" if abs(i) >= I_STATE_MIN else "inconclusive"
    if abs(v_across) >= 0.8 * abs(v_source):
        return "open"
    return "inconclusive"  # partially open, arcing or a high-resistance contact: never arm


def welded_contact_suspected(handle_open: bool | None, v_across: float, v_source: float) -> bool | None:
    """Welded contacts: handle (auxiliary contact) says OPEN but the contacts still conduct.

    Without an auxiliary contact (handle_open None) a welded contact is not distinguishable from a closed switch.
    """
    if handle_open is None:
        return None
    return handle_open and abs(v_source) >= 1.0 and abs(v_across) <= RANGES.mv_fs  # a suspicion: never arm


def intermittency_events(r_samples: list[float], factor: float = 3.0) -> list[int]:
    """Indices where the dynamic resistance jumps above factor x the running median (ASSUME detector)."""
    med = statistics.median(r_samples)
    return [k for k, r in enumerate(r_samples) if r > factor * med]


def contact_temperature_plausible(p_contact: float, dt_measured: float, r_th: float, tol: float = 0.5) -> bool:
    """Steady state: dT = P * R_th (R_th terminal -> ambient, ASSUME until characterised). False -> degradation."""
    expected = p_contact * r_th
    return abs(dt_measured - expected) <= tol * max(expected, 1.0)


# --------------------------------------------------------------------------- bridging the open contacts
def bridge_leakage(v: float, r_per_leg: float, n_series: int, faulted_shorts: int = 0) -> float:
    """Current through one measurement leg across the open switch; faulted_shorts resistors shorted."""
    remaining = n_series - faulted_shorts
    if remaining <= 0:
        return math.inf
    return v / (r_per_leg * remaining)


def downstream_voltage_via_bridge(v: float, r_bridge: float, r_downstream: float) -> float:
    """Voltage the bridge leaks onto the de-energised side (cells OFF -> r_downstream = dividers / discharge path)."""
    return v * r_downstream / (r_bridge + r_downstream)


def bridge_ok(
    v: float, r_per_leg: float, n_series: int, r_downstream: float, v_down_max: float, i_leak_max: float
) -> bool:
    """Acceptance with one shorted series resistor (single fault). Limits are open decision D-08.

    Magnitudes: the bridge sees either polarity, so -16 V must be judged like +16 V (A2-06).
    """
    i = abs(bridge_leakage(v, r_per_leg, n_series, faulted_shorts=1))
    vd = abs(downstream_voltage_via_bridge(v, r_per_leg * (n_series - 1), r_downstream))
    return i <= i_leak_max and vd <= v_down_max
