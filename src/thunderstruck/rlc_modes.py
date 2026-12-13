"""Optional RLC extension and donor components (ADR-0014, HW-006). Proposal sync 13-12-2026.

Modes: RAW (no added buffering; the reference for starter-motor simulation), FILTER (small HF filter),
CAPACITIVE (deliberately added C at the bank terminals), INDUCTIVE (deliberately added series L).
Donor values are UNMEASURED: functions refuse to compute with a donor part that has no measured value.
"""

import math
from dataclasses import dataclass
from enum import Enum


class Mode(Enum):
    RAW = "raw"
    FILTER = "filter"
    CAPACITIVE = "capacitive"
    INDUCTIVE = "inductive"


@dataclass(frozen=True)
class DonorPart:
    """A donor component; every electrical value is None until measured (M-DON-*)."""

    name: str
    kind: str  # "L", "C", ...
    value: float | None = None  # H or F, MEASURED only
    i_sat: float | None = None  # A, inductors: current where L has dropped by the chosen criterion, MEASURED only
    v_rated: float | None = None  # V, from the marking/datasheet (VERIFY)
    esr: float | None = None  # ohm, MEASURED only


DONOR = (  # reported by the user (sync 13-12-2026, HW-001); nothing characterised
    DonorPart("GoodWe large inductor 1", "L"),
    DonorPart("GoodWe large inductor 2", "L"),
    DonorPart("GoodWe large inductor 3", "L"),
    DonorPart("GoodWe DC-link capacitor bank", "C"),
)


class Unmeasured(ValueError):
    pass


def require_measured(part: DonorPart, *fields: str) -> None:
    missing = [f for f in fields if getattr(part, f) is None]
    if missing:
        raise Unmeasured(f"{part.name}: {', '.join(missing)} not measured (no invented donor values)")


def inductor_usable_at(part: DonorPart, i_peak: float, margin: float = 1.2) -> bool:
    require_measured(part, "value", "i_sat")
    return part.i_sat >= margin * i_peak


def inverter_rated_current(p_nominal: float, v_grid: float) -> float:
    """Order of magnitude of the current a donor inverter's own magnetics were designed for (P / V, RMS)."""
    return p_nominal / v_grid


# --------------------------------------------------------------------------- effect of a mode on the DUT current
def rise_time_constant(
    mode: Mode, r_load: float, l_loop: float, l_add: float = 0.0, c_add: float = 0.0, r_src: float = 0.0
) -> float:
    """Time constant of the DUT current after a load step (cells switch ON), lumped first-order view.

    RAW / FILTER: L_loop / R.  INDUCTIVE: (L_loop + L_add) / R.  CAPACITIVE: a precharged C at the bank terminals
    supplies the step, the source current follows with tau = C * (R_src || R_load).
    """
    if mode is Mode.INDUCTIVE:
        return (l_loop + l_add) / (r_load + r_src)
    if mode is Mode.CAPACITIVE:
        return c_add * (r_src * r_load) / (r_src + r_load)
    return l_loop / (r_load + r_src)


def capacitor_current(c: float, dv_dt: float) -> float:
    """Current that CH11 sees but no cell does (C between CH11 and the cells): KCL term for TS-MEAS-05."""
    return c * dv_dt


def inductive_turnoff_energy(l_add: float, i: float) -> float:
    return 0.5 * l_add * i**2


def filter_corner(r: float, c: float) -> float:
    return 1 / (2 * math.pi * r * c)


def mode_allowed_for_starter_reference(mode: Mode) -> bool:
    """Only RAW produces the unfiltered starter-motor load the instrument is meant to simulate (scope)."""
    return mode is Mode.RAW
