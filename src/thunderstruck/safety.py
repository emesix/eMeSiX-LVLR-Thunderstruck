"""Single Fault Analysis (SFA) of resistor-to-frame insulation faults with all MOSFETs OFF (safe state).

Cell model:  A --R(winding)-- M --FET pair-- B.  Orientation +1: A faces DUT+ along its string.
Frame-fault locations (REVIEW-002 C2a): "A" winding-to-case at the A terminal (worst case for the winding),
"M" / "B" thermal-pad breakdown under a FET drain tab (D1 sits on M, D2 on B). With the FETs OFF, M-B is open.

External connections are *normal conditions*, not faults: CHASSIS may be earthed (PE), a DUT pole may be
earthed (lab supply, scope, vehicle chassis). The question per case: does a current path DUT+ <-> DUT- exist,
and is it a bolted short (no resistor in the path) or resistor-limited?
"""

from dataclasses import dataclass
from itertools import product

PLUS, MINUS, CHASSIS, EARTH = "DUT+", "DUT-", "CHASSIS", "EARTH"


class _DSU:
    def __init__(self) -> None:
        self.p: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: str, b: str) -> None:
        self.p[self.find(a)] = self.find(b)


@dataclass(frozen=True)
class Condition:
    chassis_earthed: bool
    earthed_pole: str | None  # PLUS, MINUS or None


def _string_nodes(n_parallel: int, n_series: int, orient: dict[int, int]):
    """Yield (cell, A-node, B-node) for nPmS with junctions J{s}_{j}; J{s}_0 = DUT+, J{s}_m = DUT-."""
    for s in range(n_parallel):
        for j in range(n_series):
            k = s * n_series + j
            up = PLUS if j == 0 else f"J{s}_{j}"
            down = MINUS if j == n_series - 1 else f"J{s}_{j + 1}"
            yield (k, up, down) if orient.get(k, 1) == 1 else (k, down, up)


def fault_path(
    n_parallel: int,
    n_series: int,
    faulty_cell: int,
    cond: Condition,
    orient: dict[int, int] | None = None,
    location: str = "A",
) -> str:
    """'none', 'resistor-limited' or 'bolted' for one frame fault at A, M or B of a cell, all FETs OFF."""
    cells = list(_string_nodes(n_parallel, n_series, orient or {}))
    a_node, b_node = next((a, b) for k, a, b in cells if k == faulty_cell)
    fault_node = {"A": a_node, "M": f"M{faulty_cell}", "B": b_node}[location]

    zero_ohm = [(fault_node, CHASSIS)]
    if cond.chassis_earthed:
        zero_ohm.append((CHASSIS, EARTH))
    if cond.earthed_pole:
        zero_ohm.append((cond.earthed_pole, EARTH))
    windings = [(a, f"M{k}") for k, a, _ in cells]  # FET pair OFF: M-B open

    wires = _DSU()
    for a, b in zero_ohm:
        wires.union(a, b)
    if wires.find(PLUS) == wires.find(MINUS):
        return "bolted"
    net = _DSU()
    for a, b in zero_ohm + windings:
        net.union(a, b)
    return "resistor-limited" if net.find(PLUS) == net.find(MINUS) else "none"


CONDITIONS = [Condition(ce, pole) for ce, pole in product((False, True), (None, PLUS, MINUS))]


def sfa_table(
    n_parallel: int, n_series: int, orient: dict[int, int] | None = None, location: str = "A"
) -> dict[Condition, list[int]]:
    """Per condition: cells whose single frame fault gives a current path (with all FETs OFF)."""
    n = n_parallel * n_series
    return {
        c: [k for k in range(n) if fault_path(n_parallel, n_series, k, c, orient, location) != "none"]
        for c in CONDITIONS
    }


def fet_ends_orientation(n_parallel: int, n_series: int) -> dict[int, int]:
    """Orientation rule for strings of >= 2: first cell reversed, so both string ends are FET (B) side."""
    return {s * n_series: -1 for s in range(n_parallel)} if n_series >= 2 else {}


# --------------------------------------------------------------------------- shorted FET (REVIEW-002 C1)
def shorted_fet_conducts(n_series: int) -> bool:
    """One cell's switch shorted, every other FET commanded OFF: does the cell still carry current?

    In a string of >= 2 cells the series partner blocks (both directions, back-to-back pair). Only single-cell
    strings (10P1S) keep conducting. A second fault is outside the single-fault condition.
    """
    return n_series == 1


@dataclass(frozen=True)
class Source:
    """A DUT/source the user actually owns (docs/verification/capabilities.md)."""

    name: str
    v: float  # V   operating voltage
    i_lim: float | None = None  # A   current limit (None: not limited)
    energy: float | None = None  # J   stored energy (None: practically unlimited)


SOURCES = (
    Source("lab supply 60 V / 10 A (set <= 16 V)", v=16.0, i_lim=10.0),
    Source("charger 24 V / 4 A (voltage VERIFY)", v=16.0, i_lim=4.0),
    Source("car battery 100 Ah", v=12.6),
    Source("HiCap 2 x 16 V / 100 F parallel", v=16.0, energy=0.5 * 200 * 16.0**2),
)


def shorted_cell_stress(src: Source, r_cell: float = 0.6, p_rated: float = 200.0) -> dict:
    """Stress in a 10P1S cell that can no longer be switched off."""
    i = src.v / r_cell if src.i_lim is None else min(src.v / r_cell, src.i_lim)
    p = i * i * r_cell
    return {
        "i": i,
        "p": p,
        "overload": p > p_rated,
        "self_terminating": src.energy is not None,
        "energy": src.energy,
    }


def tvs_overvoltage(v_source: float, v_standoff: float = 26.0) -> bool:
    """A source above the TVS stand-off drives the TVS of every OFF cell into conduction, FET state irrelevant."""
    return v_source > v_standoff
