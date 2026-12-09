"""Single Fault Analysis (SFA) of resistor-to-frame insulation faults with all MOSFETs OFF (safe state).

Cell model:  A --R(winding)-- M --FET pair-- B.  Orientation +1: A faces DUT+ along its string.
A winding-to-case fault can sit anywhere on the winding; worst case is at the A terminal (no winding
resistance in the fault path), so the fault ties node A_k to CHASSIS. With the FETs OFF, M-B does not conduct.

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
    n_parallel: int, n_series: int, faulty_cell: int, cond: Condition, orient: dict[int, int] | None = None
) -> str:
    """'none', 'resistor-limited' or 'bolted' for one winding-to-frame fault, all FETs OFF."""
    cells = list(_string_nodes(n_parallel, n_series, orient or {}))
    fault_node = next(a for k, a, _ in cells if k == faulty_cell)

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


def sfa_table(n_parallel: int, n_series: int, orient: dict[int, int] | None = None) -> dict[Condition, list[int]]:
    """Per condition: cells whose single frame fault gives a current path (with all FETs OFF)."""
    n = n_parallel * n_series
    return {c: [k for k in range(n) if fault_path(n_parallel, n_series, k, c, orient) != "none"] for c in CONDITIONS}


def fet_ends_orientation(n_parallel: int, n_series: int) -> dict[int, int]:
    """Orientation rule for strings of >= 2: first cell reversed, so both string ends are FET (B) side."""
    return {s * n_series: -1 for s in range(n_parallel)} if n_series >= 2 else {}
