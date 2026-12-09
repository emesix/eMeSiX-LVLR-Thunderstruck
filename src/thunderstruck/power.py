"""Bank currents, conduction losses and insertion error per load cell (TS-PWR-*)."""

import math

from .params import Bank, Switch


def path_resistance(bank: Bank = Bank(), sw: Switch = Switch(), rds: float | None = None) -> float:
    """Resistor bank + two MOSFETs + shunt, excluding copper/connectors."""
    rds = sw.rds_hot_max if rds is None else rds
    return bank.r_bank + 2 * rds + sw.r_shunt


def nominal_dc_current(bank: Bank = Bank()) -> float:
    """Requirement-level current (resistors only): 16 V / 0.6 ohm."""
    return bank.v_dc_max / bank.r_bank


def nominal_ac_peak_current(bank: Bank = Bank()) -> float:
    return bank.v_ac_rms_max * math.sqrt(2) / bank.r_bank


def resistor_limited_continuous_current(bank: Bank = Bank()) -> float:
    """Current at which the bank dissipates its summed nameplate rating (thermal ceiling, unverified)."""
    return math.sqrt(bank.n_parallel * bank.p_each_rated / bank.r_bank)


def cell_losses(i_rms: float, rds: float = Switch().rds_hot_max, r_shunt: float = Switch().r_shunt) -> dict:
    """Conduction losses (W) in one cell. Switching losses negligible (no PWM, few Hz at most)."""
    p_fet = i_rms**2 * rds
    p_shunt = i_rms**2 * r_shunt
    return {"fet_each": p_fet, "fets": 2 * p_fet, "shunt": p_shunt, "total": 2 * p_fet + p_shunt}


def insertion_fraction(bank: Bank = Bank(), sw: Switch = Switch()) -> float:
    """Share of the cell resistance that is switch + shunt (calibrated out by measuring R)."""
    r_sw = 2 * sw.rds_hot_max + sw.r_shunt
    return r_sw / (bank.r_bank + r_sw)
