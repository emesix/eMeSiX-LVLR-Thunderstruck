"""Main controller (hoofdcontroller) system architecture numbers: HW-017, SFMEA-001.

Only interface arithmetic against the frozen LC200 RC2 and the requirements; no component selection.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class HeartbeatArm:
    """One heartbeat output of the main controller driving one SATA cable arm (HW-010 §2a, HC-1)."""

    v_source: float = 3.3  # ASSUME 3V3 logic on SYS_GND; level is open (HC-3)
    r_series_module: float = 1e3  # REQ  R305 per LC200 (RC2, frozen)
    r_pull_down_module: float = 10e3  # REQ  R306 per LC200 (RC2, frozen)
    modules: int = 5  # REQ  two arms of 1-in-5 (HW-010 §2a)

    @property
    def r_load(self) -> float:
        return (self.r_series_module + self.r_pull_down_module) / self.modules

    def i_source(self, r_out: float = 0.0) -> float:
        return self.v_source / (r_out + self.r_load)

    def v_module_input(self, r_out: float = 0.0) -> float:
        """Voltage at the module's isolator input (after R305/R306) when the source is high."""
        v_arm = self.v_source * self.r_load / (r_out + self.r_load)
        return v_arm * self.r_pull_down_module / (self.r_series_module + self.r_pull_down_module)

    def r_out_max(self, v_ih: float) -> float:
        """Largest source series resistance that still gives v_ih at the module input (nominal, no tolerances)."""
        k = self.r_pull_down_module / (self.r_series_module + self.r_pull_down_module)
        return self.r_load * (self.v_source * k / v_ih - 1)

    def i_short(self, r_out: float, v_other: float = 0.0) -> float:
        """Source current when the arm's heartbeat wire is shorted to a node at v_other (RS485_A/B, SYS_GND)."""
        return abs(self.v_source - v_other) / r_out


def shunt_signal(i: float, r_shunt: float) -> float:
    return i * r_shunt


def dynamic_range(i_full_scale: float, i_resolution: float) -> float:
    return i_full_scale / i_resolution


def bank_current_bounds_without_msp() -> dict[str, float]:
    """10P1S upper bound without MSP (lowest resistances, cold switches), before extra path resistance.

    Model value for sizing busbars, disconnect and CH11 margin; not a permitted source, use current or rating.
    """
    from thunderstruck import msp, safety

    r = msp.bank_r_min(with_msp=False)
    return {
        "r_bank": r,
        "i_dc": safety.V_DC_MAX / r,
        "i_peak": safety.V_PEAK_MAX / r,  # unrounded sqrt(2) x 16 V: the larger value, used for sizing
        "i_peak_22v6": 22.6 / r,  # TS-SAFE-10 arm-check limit as written (rounded)
    }


def residual_path_verdict(
    src, r_path: float, r_element: float = 0.6, p_element_rated: float = 200.0, e_element_max: float | None = None
) -> str:
    """N-1: is a path that keeps conducting with all gates off safe before human intervention (TS-SAFE-05)?

    Same rule as safety.single_cell_string_verdict, for an arbitrary remaining path (e.g. one BYPASS resistor
    across the source, or a stuck LOAD in series with an inserted BYPASS resistor). 'open' = energy-limited
    overload whose pulse rating is not yet qualified (O-26, O-33): refused until proven.
    """
    i = src.v / r_path if src.i_lim is None else min(src.v / r_path, src.i_lim)
    if i * i * r_element <= p_element_rated:
        return "permitted"
    if src.energy is None:
        return "refused"
    if e_element_max is None:
        return "open"
    return "permitted" if src.energy * r_element / r_path <= e_element_max else "refused"


def residual_path_verdict_full(resistor_verdict: str, elements_qualified: dict[str, bool]) -> str:
    """Verdict for a whole fault path, not just its resistor (third review PR #4, CA-59).

    residual_path_verdict and safety.single_cell_string_verdict judge the resistor only. A path is 'permitted'
    only if the resistor is and every other element in it (body diode, shunt, shorted TVS, copper, contacts) is
    qualified for the same profile; an unqualified element keeps the path 'open' (= refused until proven).
    """
    if resistor_verdict == "refused":
        return "refused"
    if not all(elements_qualified.values()):
        return "open"
    return resistor_verdict


def hicap_into_cells(v0: float, c: float, r_each: float, n_res: int = 2, p_rated: float = 100.0, n_cells: int = 1):
    """O-33 reference profile: an ideal capacitor discharging into n_cells identical LC200 loads (n_res parallel).

    Purely ohmic, equal resistors, no ESR, FET, diode or cable losses (third review PR #4). Per resistor: P0 = v0^2/R
    regardless of n_cells; more cells only shorten the pulse. Returns per-resistor values and the voltage time
    constant tau.
    """
    tau = (r_each / n_res) / n_cells * c
    p0 = v0**2 / r_each
    return {
        "tau": tau,
        "p0_per_resistor": p0,
        "t_above_rated": tau / 2 * math.log(p0 / p_rated) if p0 > p_rated else 0.0,
        "e_per_resistor": p0 * tau / 2,
        "charge": c * v0,
    }


def diode_energy_bound(c: float, v0: float, vf_max: float) -> float:
    """Upper bound of the energy in a series diode while a capacitor discharges through it: E <= VF_max * C * v0.

    vf_max must come from the datasheet over the current and temperature range (VERIFY); not filled in here.
    """
    return vf_max * c * v0


def module_resistor_state(r_measured: float, r_each: float = 1.2, n_parallel: int = 2, tol: float = 0.15) -> str:
    """Physical resistor fault from the module's own V/I (HW-017 §7.1). Wirewound resistors fail open or to the
    housing (earth leakage), practically never short: one open resistor of a pair doubles R, two make it infinite.

    'ok', 'one-open', 'open' or 'drift' (outside both windows: degradation, bad contact; flag and trend).
    """
    r_ok = r_each / n_parallel
    if r_measured == float("inf") or r_measured > 10 * r_each:
        return "open"
    for state, r in (("ok", r_ok), ("one-open", r_each / (n_parallel - 1))):
        if abs(r_measured - r) <= tol * r:
            return state
    return "drift"


# --------------------------------------------------------------------------- reactive current: shunt vs LEM (HW-018)
def shunt_phase_deg(f: float, l_shunt: float, r_shunt: float) -> float:
    """Phase lead of a shunt's sense voltage from its own inductance: atan(wL/R). L is a VERIFY value per part."""
    return math.degrees(math.atan(2 * math.pi * f * l_shunt / r_shunt))


def sensor_phase_deg(f: float, f_bandwidth: float) -> float:
    """Phase lag of a first-order current sensor (bandwidth only; a lower bound for a real LEM, VERIFY)."""
    return math.degrees(math.atan(f / f_bandwidth))


def skew_phase_deg(f: float, dt: float) -> float:
    """Phase error from sampling U and I dt apart (non-simultaneous ADC channels, link latency)."""
    return 360.0 * f * dt


def reactive_error(s_apparent: float, phase_error_deg: float) -> float:
    """Apparent reactive power (var) that a phase error alone creates on a purely resistive load."""
    return s_apparent * math.sin(math.radians(phase_error_deg))


# --------------------------------------------------------------------------- busbar sizing to the heatsink (HW-018 §5)
RHO_CU = 1.7241e-8  # ohm*m, annealed copper at 20 C (IEC 60028 reference value)
CV_CU = 8960 * 385  # J/(m^3*K), copper density x specific heat


def rms_current_from_cooling(p_cool: float, r_bank: float) -> float:
    """Long-term RMS bank current the cooling allows: the bank can only shed p_cool on average."""
    return math.sqrt(p_cool / r_bank)


def busbar_resistance(area_mm2: float, length_m: float) -> float:
    return RHO_CU * length_m / (area_mm2 * 1e-6)


def busbar_pulse_rise(i: float, t: float, area_mm2: float) -> float:
    """Adiabatic copper temperature rise for a current pulse (no cooling during the pulse: conservative)."""
    j = i / (area_mm2 * 1e-6)
    return RHO_CU * j**2 * t / CV_CU
