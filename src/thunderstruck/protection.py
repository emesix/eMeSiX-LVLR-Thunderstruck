"""Hardware overcurrent chain, short-circuit current and turn-off clamp energy (TS-PROT-*).

Lumped RL model of a battery fault through one cell. It shows how latency converts into peak
current and clamp energy; it does not prove MOSFET survival (SOA curves of the selected part do).
"""

import math
from dataclasses import dataclass

from .params import HICAP, WORST_CASE_FAULT, CapacitorSource, FaultCase, Switch


def fault_path_resistance(fc: FaultCase = FaultCase(), sw: Switch = Switch(), cold: bool = False) -> float:
    """Resistors bypassed, current still through the cell's MOSFETs and shunt.

    cold=False uses the hot maximum RDS(on) (typical/conservative for heating);
    cold=True uses the cold minimum, which gives the *largest* available fault current.
    """
    rds = sw.rds_cold_min if cold else sw.rds_hot_max
    return fc.r_src + fc.r_cable + 2 * rds + sw.r_shunt


def short_circuit_current(fc: FaultCase = FaultCase(), sw: Switch = Switch(), cold: bool = False) -> float:
    """Steady-state current through the cell if nothing interrupts (resistors bypassed)."""
    return fc.v_src / fault_path_resistance(fc, sw, cold)


def bypass_short_circuit_current(fc: FaultCase = FaultCase()) -> float:
    """External bypass: a patch lead shorts the source past the cell entirely.

    No cell MOSFET, shunt or comparator is in this path, so no LC200 can detect or interrupt it.
    Only central source protection (main fuse / contactor in the CH11 path) can.
    """
    return fc.v_src / (fc.r_src + fc.r_cable)


def tau(fc: FaultCase = FaultCase(), sw: Switch = Switch(), cold: bool = False) -> float:
    return fc.l_loop / fault_path_resistance(fc, sw, cold)


def current_at(t: float, fc: FaultCase = FaultCase(), sw: Switch = Switch(), cold: bool = False) -> float:
    """i(t) after the fault at t=0, starting from fc.i_pre."""
    i_sc = short_circuit_current(fc, sw, cold)
    return i_sc + (fc.i_pre - i_sc) * math.exp(-t / tau(fc, sw, cold))


def time_to_threshold(i_trip: float, fc: FaultCase = FaultCase(), sw: Switch = Switch(), cold: bool = False) -> float:
    i_sc = short_circuit_current(fc, sw, cold)
    if i_trip <= fc.i_pre:
        return 0.0
    if i_trip >= i_sc:
        return math.inf
    return -tau(fc, sw, cold) * math.log((i_sc - i_trip) / (i_sc - fc.i_pre))


@dataclass(frozen=True)
class TripChain:
    """Latency contributions (s) from threshold crossing to channel current interrupted. All ASSUME."""

    amp: float = 2.0e-6  # INA181 step response at gain 50 (VERIFY bandwidth/slew)
    filt: float = 0.0  # fast path taps INA output before the anti-alias filter
    comparator: float = 0.5e-6
    latch_logic: float = 0.1e-6
    driver: float = 0.1e-6  # UCC27511-class propagation (VERIFY)
    gate_discharge: float = 1.0e-6  # see gate_turnoff_time()

    @property
    def total(self) -> float:
        return self.amp + self.filt + self.comparator + self.latch_logic + self.driver + self.gate_discharge


def gate_turnoff_time(
    r_gate_off: float, r_sink: float, c_iss: float, v_drive: float, v_plateau: float, q_gd: float
) -> float:
    """Time to discharge the gate from v_drive to the Miller plateau plus the Miller interval."""
    r = r_gate_off + r_sink
    t_to_plateau = r * c_iss * math.log(v_drive / v_plateau)
    t_miller = q_gd * r / v_plateau
    return t_to_plateau + t_miller


def peak_current(
    i_trip: float,
    chain: TripChain = TripChain(),
    fc: FaultCase = FaultCase(),
    sw: Switch = Switch(),
    cold: bool = False,
) -> float:
    t0 = time_to_threshold(i_trip, fc, sw, cold)
    return current_at(t0 + chain.total, fc, sw, cold)


@dataclass(frozen=True)
class ClampPoint:
    """A TVS clamp voltage together with the current at which it is known (HDA-002 HDA2-04).

    A bare number such as 42 V must not silently become 'the clamp at 100 A': the datasheet gives V_C only at I_PP.
    validated=True means the value is a datasheet or measured point valid up to i_valid; anything else is an
    assumption for arithmetic only.
    """

    v_clamp: float
    i_valid: float
    validated: bool
    source: str


SMCJ26CA_DATASHEET = ClampPoint(42.1, 35.7, True, "SMCJ26CA datasheet V_C at I_PP (research-2026-12-09)")


def clamp_point_covers(point: ClampPoint, i_peak: float) -> bool:
    """True only if the clamp voltage is a validated value at (at least) this current."""
    return point.validated and i_peak <= point.i_valid


def clamp_energy(i_peak: float, v_clamp: float, fc: FaultCase = FaultCase()) -> float:
    """Energy (J) into the TVS/avalanche while the loop inductance discharges against the source."""
    if v_clamp <= fc.v_src:
        raise ValueError("clamp voltage must exceed source voltage or current never decays")
    return 0.5 * fc.l_loop * i_peak**2 * v_clamp / (v_clamp - fc.v_src)


def clamp_time(i_peak: float, v_clamp: float, fc: FaultCase = FaultCase()) -> float:
    return fc.l_loop * i_peak / (v_clamp - fc.v_src)


def drain_overshoot(v_clamp: float, l_local: float, i_peak: float, t_fall: float) -> float:
    """VDS peak: TVS clamp plus L*di/dt of the stray inductance between TVS and MOSFET."""
    return v_clamp + l_local * i_peak / t_fall


def fuse_ok(
    breaking_capacity_a: float,
    fc: FaultCase = WORST_CASE_FAULT,
    sw: Switch = Switch(),
    margin: float = 1.5,
    bypass: bool = False,
) -> bool:
    """DC breaking capacity must cover the available fault current with margin.

    Default: worst case through a cell (cold minimum RDS(on), WORST_CASE_FAULT). bypass=True: external bypass
    outside every module (only source + cable) - the duty of the central fuse.
    """
    i = bypass_short_circuit_current(fc) if bypass else short_circuit_current(fc, sw, cold=True)
    return breaking_capacity_a >= margin * i


# --------------------------------------------------------------------------- energy-limited source (HDA-05)
def capacitor_droop(i: float, t: float, c: float) -> float:
    """Voltage drop (V) of a capacitor delivering current i for time t (charge removed / C)."""
    return i * t / c


def capacitor_discharge(src: CapacitorSource, r_path: float) -> dict:
    """Uninterrupted discharge into a resistive path (overdamped: R >> 2*sqrt(L/C)), from v_max.

    i(t) = V/R * exp(-t/RC), so the event is finite: I^2t = C*V^2 / (2R), energy = C*V^2 / 2.
    """
    r = src.esr + src.r_cable + r_path
    return {
        "i0": src.v_max / r,
        "tau": r * src.c,
        "i2t": src.c * src.v_max**2 / (2 * r),
        "energy": src.energy,
        "overdamped": r > 2 * math.sqrt(src.l_loop / src.c),
    }


def esr_where_capacitor_dominates(src: CapacitorSource = HICAP, battery: FaultCase = WORST_CASE_FAULT) -> float:
    """ESR below which the capacitor's external-bypass current exceeds the battery worst case."""
    return src.v_max / bypass_short_circuit_current(battery) - src.r_cable


def required_central_breaking_capacity(cases: tuple[FaultCase, ...], margin: float = 1.5) -> float:
    """Central protection (TS-PROT-08) must cover the external bypass of the worst admissible source."""
    return margin * max(bypass_short_circuit_current(fc) for fc in cases)
