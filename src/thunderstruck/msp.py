"""Main Switching PCB (MSP): functional model of the two-pole electronic switch (ADR-0011, HW-003).

Proposal from the architecture sync of 13-12-2026, NOT an accepted design: every number here is an example used
to size and compare, never a component selection (no FET type, count, threshold or clamp is decided).

Topology (per pole one bidirectional stage = back-to-back N-MOSFETs with common source, N parallel per position):

    DUT+ -- fuse -- isolation switch -- [feed stage  a|b] -- busbar+ -- cells -- busbar- -- [return stage a|b] -- DUT-

Direction +1 = current from the source side into the bank through the feed stage. In each stage, FET "a" has its
drain on the source side, FET "b" on the bank side (return stage mirrored, so "+1 enters at a" holds for both).
"""

import math
from dataclasses import dataclass
from itertools import product

from .branch_currents import CELL, V_DC_MAX, V_PEAK_MAX
from .params import WORST_CASE_FAULT, FaultCase

OK, SHORT, OPEN = "ok", "short", "open"  # OPEN = no conduction at all, body diode included (bond lift, cracked die)
FETS = ("feed.a", "feed.b", "ret.a", "ret.b")
STAGES = ("feed", "ret")


@dataclass(frozen=True)
class MspStage:
    n_parallel: int = 8  # ASSUME example count per position to size losses; NOT a selection (D-03)
    rds_hot: float = 2.0e-3  # VERIFY ohm per FET hot, IPT012N08N5 graph reading (as switch_platform.SwitchRating)
    rds_cold: float = 0.7e-3  # ASSUME ohm per FET, lowest plausible (as params.Switch.rds_cold_min)
    share_worst: float = 1.2  # ASSUME current of the hottest parallel FET relative to the mean
    v_body_diode_min: float = 0.5  # ASSUME V at low current; per-part datasheet value VERIFY once a part is chosen
    v_body_diode_typ: float = 0.8  # ASSUME V at full current (VERIFY)

    def r_stage(self, hot: bool = True) -> float:
        """Two positions in series, n_parallel FETs per position."""
        return 2 * (self.rds_hot if hot else self.rds_cold) / self.n_parallel


STAGE = MspStage()
N_CELLS = 10  # REQ


# --------------------------------------------------------------------------- system currents
def bank_r_min(stage: MspStage = STAGE, with_msp: bool = True) -> float:
    """10P1S, lowest resistances (resistor tolerance -5 %, cold switches): highest possible bank current."""
    r = CELL.r_cell_min / N_CELLS
    return r + (2 * stage.r_stage(hot=False) if with_msp else 0.0)


def max_dc_current(stage: MspStage = STAGE) -> float:
    return V_DC_MAX / bank_r_min(stage)


def max_ac_peak_current(stage: MspStage = STAGE) -> float:
    return V_PEAK_MAX / bank_r_min(stage)


def nominal_dc_current() -> float:
    """The '263 A at 16 V' of HW-001: nominal 0.6 ohm cells with the hot switch design maximum (2 x 4 + 0.5 mOhm)."""
    r_cell = 0.6 + 2 * 4e-3 + 0.5e-3
    return V_DC_MAX / (r_cell / N_CELLS)


def stage_loss(i_rms: float, stage: MspStage = STAGE, hot: bool = True) -> float:
    return i_rms**2 * stage.r_stage(hot)


def hottest_fet_loss(i_rms: float, stage: MspStage = STAGE) -> float:
    return (stage.share_worst * i_rms / stage.n_parallel) ** 2 * stage.rds_hot


def on_state_stage_voltage(i: float, stage: MspStage = STAGE, hot: bool = True) -> float:
    return i * stage.r_stage(hot)


def body_diode_loss(i: float, stage: MspStage = STAGE) -> float:
    """One position conducting through its body diodes (other FET of the pair stuck off or not driven)."""
    return stage.v_body_diode_typ * i


# --------------------------------------------------------------------------- conduction truth table
def _channel(cmd_on: bool, state: str) -> bool:
    return state == SHORT or (state == OK and cmd_on)


def stage_conducts(cmd: tuple[bool, bool], state: tuple[str, str], direction: int) -> str:
    """'blocked', 'channel' or 'body-diode' for one back-to-back stage.

    The FET entered at its drain needs a conducting channel (its body diode is reverse biased); the second FET
    conducts through its channel or, if that is off, through its forward-biased body diode.
    """
    first, second = (0, 1) if direction > 0 else (1, 0)
    if OPEN in state or not _channel(cmd[first], state[first]):
        return "blocked"
    return "channel" if _channel(cmd[second], state[second]) else "body-diode"


def system_conducts(cmd: dict[str, bool], faults: dict[str, str], direction: int) -> str:
    """Feed and return stage in series: the loop conducts only if both stages conduct in that direction."""
    res = []
    for st in STAGES:
        c = (cmd[f"{st}.a"], cmd[f"{st}.b"])
        s = (faults.get(f"{st}.a", OK), faults.get(f"{st}.b", OK))
        res.append(stage_conducts(c, s, direction))
    if "blocked" in res:
        return "blocked"
    return "body-diode" if "body-diode" in res else "channel"


ALL_OFF = dict.fromkeys(FETS, False)
ALL_ON = dict.fromkeys(FETS, True)


def single_faults() -> list[dict[str, str]]:
    return [{f: s} for f in FETS for s in (SHORT, OPEN)]


def blocks_both_directions(faults: dict[str, str]) -> bool:
    return all(system_conducts(ALL_OFF, faults, d) == "blocked" for d in (+1, -1))


# --------------------------------------------------------------------------- pre-arm diagnosis (HW-003 §5)
def diagnostic_signature(faults: dict[str, str], polarity: int) -> tuple[bool, ...]:
    """Observed 'current flows' for all 16 gate patterns, cells OFF, defined downstream load (discharge path).

    The current is limited by the source and the discharge resistor, not by the stages, so every pattern is safe to
    apply (HW-003 §5). With AC (polarity 0) both half-waves are observed.
    """
    dirs = (+1, -1) if polarity == 0 else (polarity,)
    sig = []
    for bits in product((False, True), repeat=4):
        cmd = dict(zip(FETS, bits, strict=True))
        sig.append(any(system_conducts(cmd, faults, d) != "blocked" for d in dirs))
    return tuple(sig)


def detected(faults: dict[str, str], polarity: int) -> bool:
    return diagnostic_signature(faults, polarity) != diagnostic_signature({}, polarity)


# --------------------------------------------------------------------------- hardware interlock (HW-003 §6)
INTERLOCK_INPUTS = (
    "heartbeat_ok",  # controller software alive (pulse train, as LC200 TS-PROT-07)
    "gate_supply_ok",  # UVLO of the isolated gate supplies above the RDS(on) specification point
    "oc_latch_clear",  # MSP overcurrent latch not set
    "imd_ok",  # insulation monitoring DUT+/DUT- <-> CHASSIS above threshold (TS-SAFE-02/03)
    "rcm_ok",  # residual current monitor below threshold (ADR-0012, optional channel)
    "isolation_switch_closed",  # auxiliary contact of the mechanical isolation switch (if the part has one, D-06)
    "estop_ok",  # emergency stop loop closed
    "temperature_ok",  # hardware comparators on MSP heatsink / isolation switch / busbar sensors
    "arm_command",  # controller command, last in the chain
)


def interlock_permits(inputs: dict[str, bool]) -> bool:
    """GATE_EN of both MSP stages: AND of active-high 'ok' signals.

    A missing input (broken wire, unpowered sensor, MCU in reset) reads False, so the default is OFF. The same
    signal gates the heartbeat line to the LC200 cells (common hardware interlock, TS-SAFE-04).
    """
    return all(inputs.get(k, False) for k in INTERLOCK_INPUTS)


# --------------------------------------------------------------------------- interruption of a downstream fault
@dataclass(frozen=True)
class MspTrip:
    i_trip: float = 450.0  # ASSUME example threshold, above the largest normal peak; NOT decided (D-04)
    latency: float = 2.0e-6  # ASSUME threshold crossing -> stage current falling (comparator + driver + gate)


def downstream_bypass_peak(
    trip: MspTrip = MspTrip(), fc: FaultCase = WORST_CASE_FAULT, stage: MspStage = STAGE, i_pre: float | None = None
) -> dict:
    """A short on the patch panel or busbars, downstream of the MSP: the source drives through both stages.

    This is the case no LC200 can see (external bypass, TS-PROT-08) and that until now only the central fuse covered.
    Lumped RL as protection.py; i_pre defaults to the full-load current.
    """
    r = fc.r_src + fc.r_cable + 2 * stage.r_stage(hot=False)
    i_sc = fc.v_src / r
    tau = fc.l_loop / r
    i0 = max_dc_current(stage) if i_pre is None else i_pre
    t_trip = -tau * math.log((i_sc - trip.i_trip) / (i_sc - i0)) if trip.i_trip > i0 else 0.0
    t_peak = t_trip + trip.latency
    i_peak = i_sc + (i0 - i_sc) * math.exp(-t_peak / tau)
    return {"i_sc": i_sc, "tau": tau, "t_trip": t_trip, "i_peak": i_peak, "i_peak_per_fet": i_peak / stage.n_parallel}


def trip_above_normal_peak(trip: MspTrip = MspTrip(), stage: MspStage = STAGE, margin: float = 1.1) -> bool:
    return trip.i_trip >= margin * max_ac_peak_current(stage)
