"""Single Fault Analysis (SFA) of resistor-to-frame insulation faults with all MOSFETs OFF (safe state).

Cell model:  A --R(winding)-- M --FET pair-- B.  Orientation +1: A faces DUT+ along its string.
Frame-fault locations (REVIEW-002 C2a): "A" winding-to-case at the A terminal (worst case for the winding),
"M" / "B" thermal-pad breakdown under a FET drain tab (D1 sits on M, D2 on B). With the FETs OFF, M-B is open.

External connections are *normal conditions*, not faults: CHASSIS may be earthed (PE), a DUT pole may be
earthed (lab supply, scope, vehicle chassis). The question per case: does a current path DUT+ <-> DUT- exist,
and is it a bolted short (no resistor in the path) or resistor-limited?
"""

import math
from dataclasses import dataclass
from itertools import product

from .params import HICAP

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
    fets_on: frozenset[int] = frozenset(),
) -> str:
    """'none', 'resistor-limited' or 'bolted' for one frame fault at A, M or B of a cell.

    Default all FETs OFF; cells in fets_on conduct (M-B closed, ~0 Ohm) as in a running test (A2-06).
    """
    cells = list(_string_nodes(n_parallel, n_series, orient or {}))
    a_node, b_node = next((a, b) for k, a, b in cells if k == faulty_cell)
    fault_node = {"A": a_node, "M": f"M{faulty_cell}", "B": b_node}[location]

    zero_ohm = [(fault_node, CHASSIS)]
    if cond.chassis_earthed:
        zero_ohm.append((CHASSIS, EARTH))
    if cond.earthed_pole:
        zero_ohm.append((cond.earthed_pole, EARTH))
    windings = [(a, f"M{k}") for k, a, _ in cells]  # resistor A-M; FET pair OFF: M-B open
    zero_ohm += [(f"M{k}", b) for k, _, b in cells if k in fets_on]  # FET pair ON: M-B closed

    wires = _DSU()
    for a, b in zero_ohm:
        wires.union(a, b)
    if wires.find(PLUS) == wires.find(MINUS):
        return "bolted"
    # Residual current flows only if the fault edge lies on a path from PLUS to MINUS. With conducting cells the load
    # itself already joins the poles, so "PLUS and MINUS connected" says nothing about the fault edge (A2-06).
    return "resistor-limited" if _edge_on_source_path(zero_ohm + windings, (fault_node, CHASSIS)) else "none"


def _edge_on_source_path(edges: list[tuple[str, str]], fault: tuple[str, str]) -> bool:
    """True if some simple PLUS-MINUS path in the undirected graph uses the edge `fault`."""
    adj: dict[str, list[tuple[str, int]]] = {}
    for idx, (a, b) in enumerate(edges):
        adj.setdefault(a, []).append((b, idx))
        adj.setdefault(b, []).append((a, idx))
    target = edges.index(fault)
    seen = {PLUS}

    def dfs(node: str, used: bool) -> bool:
        if node == MINUS:
            return used
        for nxt, idx in adj.get(node, []):
            if nxt not in seen:
                seen.add(nxt)
                if dfs(nxt, used or idx == target):
                    return True
                seen.discard(nxt)
        return False

    return dfs(PLUS, False)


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


SOURCES = (  # admissible DUTs in rev. A
    Source("lab supply 60 V / 10 A (set <= 16 V)", v=16.0, i_lim=10.0),
    Source("car battery 100 Ah", v=12.6),
    Source("HiCap 2 x 16 V / 100 F parallel", v=HICAP.v_max, energy=HICAP.energy),
)
EXCLUDED_SOURCES_REV_A = (Source("charger 24 V / 4 A", v=24.0, i_lim=4.0),)  # HDA-06: nominal 24 V > 16 V

# AUDIT-001 #1 example starter pulse (240 A x 14.4 V x 5 s) spread over 10 cells: the per-cell energy of a normal test
REF_TEST_ENERGY_PER_CELL = 240 * 14.4 * 5 / 10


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


def single_cell_string_verdict(
    src: Source, r_cell: float = 0.6, p_rated: float = 200.0, e_cell_max: float | None = None
) -> str:
    """HDA-04: is the state after a stuck cell in a 1-cell string safe *before* human intervention (TS-SAFE-05)?

    'permitted': stress within the nameplate rating. 'refused': overload from a source without an energy limit.
    'open': energy-limited overload; depends on the qualified pulse energy of one cell (O-26, TS-THERM-05),
    passed as e_cell_max once known.
    """
    s = shorted_cell_stress(src, r_cell, p_rated)
    if not s["overload"]:
        return "permitted"
    if src.energy is None:
        return "refused"
    if e_cell_max is None:
        return "open"
    return "permitted" if src.energy <= e_cell_max else "refused"


def shared_dump_energy_per_cell(src: Source, n_cells: int = 10) -> float:
    """Software-only reaction (proposal): switch every healthy cell on, so an energy-limited source discharges
    evenly into n identical parallel cells instead of into the stuck one."""
    if src.energy is None:
        raise ValueError("only meaningful for an energy-limited source")
    return src.energy / n_cells


# --------------------------------------------------------------------------- source overvoltage (HDA-06)
V_DC_MAX = 16.0  # REQ  TS-SYS-05, either polarity
V_AC_RMS_MAX = 16.0  # REQ  TS-SYS-05
V_PEAK_MAX = V_AC_RMS_MAX * math.sqrt(2)  # REQ  derived: sine crest factor; 22.6 V


@dataclass(frozen=True)
class Tvs:
    """SMCJ26CA (BORN, LCSC C152084). Only V_C @ I_PP is checked against the datasheet (research-2026-12-09)."""

    v_rwm: float = 26.0  # VERIFY stand-off: leakage specified up to here
    v_br_min: float = 28.9  # VERIFY breakdown at 1 mA: conduction starts
    v_c: float = 42.1  # datasheet: clamp at i_pp
    i_pp: float = 35.7  # datasheet: A


def arm_voltage_ok(v_mean: float, v_rms: float, v_peak: float) -> bool:
    """Pre-arm check by CH11 on three separate quantities (all magnitudes in V).

    The peak limit is the unrounded sqrt(2) x 16 V = 22.627 V; "22.6 V" in the docs is a rounded label (A2-05).
    Non-finite values and a negative RMS are invalid readings and never pass.
    """
    if not all(map(math.isfinite, (v_mean, v_rms, v_peak))) or v_rms < 0:
        return False
    return abs(v_mean) <= V_DC_MAX and v_rms <= V_AC_RMS_MAX and abs(v_peak) <= V_PEAK_MAX


def tvs_region(v_peak: float, tvs: Tvs = Tvs()) -> str:
    """What the TVS of an OFF cell does at the source's instantaneous peak voltage, FET state irrelevant."""
    v = abs(v_peak)
    if v <= tvs.v_rwm:
        return "stand-off"
    if v < tvs.v_br_min:
        return "leakage unspecified"
    return "conducting"  # a source that can supply current then dissipates ~V_BR * I in the TVS
