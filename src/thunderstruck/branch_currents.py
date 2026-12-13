"""Local currents per cell, per resistor and per conductor for every valid nPmS configuration (HW-004, RSP).

Answers the sync question (13-12-2026): which current must a *local* switch cell carry, as opposed to the total
bank current that only the busbars and the Main Switching PCB (MSP) see. Every cell has its own resistors in
series with its own switch, so a cell's current is bounded by V_cell / R_cell, whatever the other cells do.

All voltages are instantaneous magnitudes; AC uses the sine peak (crest factor sqrt(2)) unless stated.
"""

import math
from dataclasses import dataclass
from itertools import product

from .params import Bank, Switch


@dataclass(frozen=True)
class CellPath:
    r_each_nom: float = Bank().r_each  # REQ  1.2 ohm
    r_tol: float = 0.05  # MEASURED marking "1.2ΩJ" = +-5 % (HW-002 §1); actual values still to be measured (O-26)
    n_res: int = Bank().n_parallel  # REQ  2 resistors per cell
    rds_cold_min: float = Switch().rds_cold_min  # ASSUME 0.7 mOhm (lowest switch resistance -> highest current)
    r_shunt: float = Switch().r_shunt  # REQ  0.5 mOhm

    @property
    def r_each_min(self) -> float:
        return self.r_each_nom * (1 - self.r_tol)

    @property
    def r_cell_min(self) -> float:
        return self.r_each_min / self.n_res + 2 * self.rds_cold_min + self.r_shunt


CELL = CellPath()
V_DC_MAX = Bank().v_dc_max  # REQ 16 V
V_PEAK_MAX = Bank().v_ac_rms_max * math.sqrt(2)  # REQ derived 22.6 V
VALID_TOPOLOGIES = ((10, 1), (5, 2), (2, 5), (1, 10))  # (n parallel strings, m cells per string), ADR-0010


def string_current(v: float, m: int, cell: CellPath = CELL) -> float:
    """Current of one string of m cells, all ON, lowest resistances (worst case for current)."""
    return v / (m * cell.r_cell_min)


def local_currents(n: int, m: int, v: float, cell: CellPath = CELL) -> dict:
    """Per-element currents for nPmS at instantaneous voltage v, all cells ON."""
    i_cell = string_current(v, m, cell)
    return {"cell": i_cell, "resistor": i_cell / cell.n_res, "busbar": n * i_cell}


def max_cell_current_any_mask(n: int, m: int, v: float, cell: CellPath = CELL, r_off: float = 1e5) -> float:
    """Brute force over all 2^(n*m) switch masks: the highest current in any single cell.

    OFF cells are modelled as r_off (sense dividers); a series string carries the same current through every cell.
    """
    best = 0.0
    for mask in product((0, 1), repeat=n * m):
        for s in range(n):
            r = sum(cell.r_cell_min if mask[s * m + j] else r_off for j in range(m))
            best = max(best, v / r)
    return best


def max_cell_current_bound(v: float, cell: CellPath = CELL) -> float:
    """Upper bound for every configuration, mask, transition and series patch error: full v across one cell."""
    return v / cell.r_cell_min


def max_resistor_current_bound(v: float, cell: CellPath = CELL) -> float:
    """One resistor sees at most v / R_each_min, also if its partner is open (the cell current then halves)."""
    return v / cell.r_each_min


def off_cell_voltage_in_string(v: float, m: int) -> float:
    """Transition state: one cell of a string OFF, the others ON. The OFF cell blocks the full string voltage."""
    return v if m >= 1 else 0.0


# --------------------------------------------------------------------------- PCB copper (RSP / LC200 board)
RHO_CU_20C = 1.72e-8  # ohm m, physical constant (annealed copper, 20 °C)
ALPHA_CU = 0.00393  # 1/K, physical constant
OZ_THICKNESS = {1: 35e-6, 2: 70e-6}  # m, nominal finished copper per oz (fabrication tolerance VERIFY)


def trace_resistance(length: float, width: float, thickness: float, t_c: float = 20.0) -> float:
    return RHO_CU_20C * (1 + ALPHA_CU * (t_c - 20.0)) * length / (width * thickness)


def ipc2221_width(i: float, dt: float, thickness: float, external: bool = True) -> float:
    """Trace width (m) from the IPC-2221 empirical chart fit I = k * dT^0.44 * A^0.725 (A in mil^2).

    Orientation only: the fit is conservative for wide traces and ignores neighbouring heat sources
    (100 W resistors right below the LC200 board). Real copper temperature: thermal simulation + IR (TS-PLAT-05).
    """
    k = 0.048 if external else 0.024
    area_mil2 = (i / (k * dt**0.44)) ** (1 / 0.725)
    thickness_mil = thickness / 25.4e-6
    return area_mil2 / thickness_mil * 25.4e-6


# --------------------------------------------------------------------------- FET cooling options (HW-004 §4)
K_CU = 385.0  # W/(m K), physical constant


def via_thermal_resistance(drill: float = 0.3e-3, plating: float = 25e-6, board: float = 1.6e-3) -> float:
    """Single plated via, barrel conduction only (fill and pads ignored)."""
    r_in = drill / 2
    area = math.pi * ((r_in + plating) ** 2 - r_in**2)
    return board / (K_CU * area)


def via_array_resistance(n: int, **kw) -> float:
    return via_thermal_resistance(**kw) / n


def pad_thermal_resistance(thickness: float, k: float, area: float) -> float:
    """Electrically insulating thermal interface (pad/foil), one-dimensional conduction."""
    return thickness / (k * area)


def fet_loss(i_rms: float, rds: float) -> float:
    return i_rms**2 * rds
