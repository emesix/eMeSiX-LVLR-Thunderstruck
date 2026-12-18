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


def residual_path_verdict_full(
    resistor_verdict: str, elements_qualified: dict[str, bool], required: frozenset[str] | set[str]
) -> str:
    """Verdict for a whole fault path, not just its resistor (third review PR #4, CA-59; fourth review CA-68).

    The profile names the elements its path contains (`required`). A missing or unqualified element keeps the path
    'open' (= refused until proven); an empty or partial input never releases.
    """
    if resistor_verdict == "refused":
        return "refused"
    if not required or not set(required) <= elements_qualified.keys():
        return "open"
    if not all(elements_qualified[k] is True for k in required):  # A2-03: only a real bool True qualifies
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


# --------------------------------------------------------------------------- HW-019 (fourth review PR #4)
RES, CAP, IND = "RES", "CAP", "IND"


def failsafe_bias(v_supply: float, r_bias: float, n_terminations: int, r_term: float = 120.0) -> float:
    """Idle differential voltage of one RS-485 segment with pull-up/pull-down r_bias and n terminations."""
    rt = r_term / n_terminations
    return v_supply * rt / (2 * r_bias + rt)


def command_mask(roles: dict[int, str], mask: set[int], allow_reactive: frozenset[int] = frozenset()) -> set[int]:
    """Bits that may actually be switched on: RES only, plus CAP/IND cells the profile explicitly allows.

    A generic all-on, a topology mask or R3 ("all healthy cells on") never switches a CAP/IND cell (CA-62).
    """
    return {m for m in mask if roles.get(m) == RES or (m in allow_reactive and roles.get(m) in (CAP, IND))}


def heartbeat_restore_allowed(
    expected_arms: set[str], arms: dict[str, list[int] | None], fresh_off_acks: set[tuple[str, int]]
) -> bool:
    """Restore the shared heartbeats only if every module that could receive one, on every physical arm, has
    freshly confirmed 'off' (S-26, CA-62, CA-69).

    expected_arms comes from the MCB configuration (the physical outputs), not from discovery: an arm that is
    missing from `arms` or has unknown occupancy (None) blocks. `[]` means proven empty. Acknowledgements are keyed
    by (arm, local address), so an address on B never stands in for the same address on A (TS-ID-08).
    """
    if not expected_arms or set(arms) != set(expected_arms):
        return False
    if any(mods is None for mods in arms.values()):
        return False
    if any(len(mods) != len(set(mods)) for mods in arms.values()):
        return False  # A2-04: a duplicate address on one arm is two modules behind one acknowledgement
    return all((arm, m) in fresh_off_acks for arm, mods in arms.items() for m in mods)


def _finite_positive(x: float | None) -> bool:
    return x is not None and math.isfinite(x) and x > 0


def cap_close_allowed(v_step: float | None, r_path_min: float | None, i_max: float | None) -> bool:
    """CAP cell: close only if the voltage across the path about to close (measured by that LC200 just before:
    V_DA - V_B) is valid and drives at most i_max through the bounded path of this patch (CA-63).

    r_path_min (the minimum resistance of that path) and i_max come from the profile and must be finite and positive:
    an unknown path or a missing limit never permits (CA-70).
    """
    if v_step is None or not math.isfinite(v_step):
        return False
    if not (_finite_positive(r_path_min) and _finite_positive(i_max)):
        return False
    return abs(v_step) / r_path_min <= i_max


def bleed_time(c: float, r_bleed: float, v0: float, v_safe: float) -> float:
    """Time for a passive bleeder to bring a capacitor from v0 to v_safe."""
    return r_bleed * c * math.log(v0 / v_safe)


# --- HW-020 part 2: MCB periphery -----------------------------------------------------------------------------
# TPS27S100B high-side switch per arm (TI SLVSE42B, checked 17-12-2026)
HSS_V_ILIM_TH = 1.233  # VERIFY checked: VIMON(th), table 6.5
HSS_K_ILIM = 2000.0  # VERIFY checked: K(ILIM)
HSS_K_IMON = 500.0  # VERIFY checked: K(IMON)
HSS_ILIM_TOL_WARM = 0.20  # VERIFY checked: external current-limit accuracy, Ilimit >= 0.5 A, 25..150 degC
HSS_ILIM_TOL_COLD = 0.28  # VERIFY checked: idem, -40..25 degC
HSS_V_IMON_FAULT_MAX = 4.9  # VERIFY checked: VIMON(H) max in fault mode
HSS_V_ABS_TRANSIENT = 48.0  # VERIFY checked: supply, transients < 400 ms
MCU_V_PIN_MAX = 3.6  # ASSUME 3V3 + 0.3 V for a TT_a pin; check per pin in DS13560 before layout


def hss_r_ilim(i_limit: float) -> float:
    """R_ILIM for a TPS27S100 external current limit (datasheet eq. 2)."""
    return HSS_V_ILIM_TH * HSS_K_ILIM / i_limit


def hss_limit_band(r_ilim: float, tol: float = HSS_ILIM_TOL_COLD) -> tuple[float, float]:
    """Worst-case current-limit band for a given R_ILIM."""
    i = HSS_V_ILIM_TH * HSS_K_ILIM / r_ilim
    return i * (1 - tol), i * (1 + tol)


def imon_adc_voltage(i_load: float, r_top: float, r_bottom: float) -> float:
    """Voltage at the ADC pin: IMON current into a divider r_top + r_bottom to SYS_GND, tapped at r_bottom."""
    return i_load / HSS_K_IMON * r_bottom


def imon_fault_adc_voltage(r_top: float, r_bottom: float) -> float:
    """In fault mode IMON is pulled up to VIMON(H): the divider must keep the ADC pin below its maximum."""
    return HSS_V_IMON_FAULT_MAX * r_bottom / (r_top + r_bottom)


def rail_budget(loads: dict[str, float]) -> float:
    """Sum of the currents on one rail."""
    return sum(loads.values())


def buck_input_current(v_out: float, i_out: float, v_in: float, efficiency: float) -> float:
    return v_out * i_out / (efficiency * v_in)


# --- AUDIT-002: energy after STOP, shared heatsink, cooling interval (O-33, A2-03) -----------------------------
def stop_energy_per_resistor(c: float, v0: float, n_branches: int = 10, n_res: int = 2, v_stop: float = 0.0) -> float:
    """Ideal ohmic worst case for ONE branch that keeps conducting (S-28 as an ohmic limit, no losses elsewhere).

    All n_branches share equally from v0 down to v_stop; then the healthy branches stop and the stuck branch alone
    takes the rest of the capacitor energy. n_branches=1 means the stuck branch is alone from the start.
    """
    shared = 0.5 * c * (v0**2 - v_stop**2) / (n_branches * n_res)
    alone = 0.5 * c * v_stop**2 / n_res
    return shared + alone


def shared_sink_ok(path_powers: list[float], p_cool: float) -> bool:
    """A2-03: elements that each pass locally can together overload the one heatsink."""
    return sum(path_powers) <= p_cool


def min_test_interval(e_heat: float, p_cool: float) -> float:
    """Average lower bound between pulses; not a safe repeat time (hottest element and joints govern)."""
    return e_heat / p_cool


def hb_buffer_voltage_needed(v_ih: float, r_out: float, arm: "HeartbeatArm", tol: float = 0.01) -> float:
    """Buffer output for v_ih at the module isolator; tolerances R305 high, R306 low, R_out high."""
    r305 = arm.r_series_module * (1 + tol)
    r306 = arm.r_pull_down_module * (1 - tol)
    r_load = (r305 + r306) / arm.modules
    v_arm = v_ih * (r305 + r306) / r306
    return v_arm * (r_load + r_out * (1 + tol)) / r_load
