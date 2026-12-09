"""TS-EMC-01..07: wire-wound resistor parasitics (illustrative inputs; real L/M are VERIFY by measurement)."""

import math

import pytest

from thunderstruck import emc

L = 2e-6  # illustrative per-resistor inductance, NOT a measured value
R_BANK = 0.6


def test_uncoupled_parallel_halves_inductance():
    assert emc.parallel_coupled_inductance(L, L, 0) == pytest.approx(L / 2)


def test_reverse_connection_compensates_field():  # TS-EMC-03
    m = emc.coupling_to_mutual(0.5, L, L)
    aiding = emc.parallel_coupled_inductance(L, L, m)
    opposing = emc.parallel_coupled_inductance(L, L, -m)
    assert aiding == pytest.approx((L + m) / 2)
    assert opposing == pytest.approx((L - m) / 2)
    assert opposing / aiding == pytest.approx(1 / 3)  # k = 0.5: 3x lower with reversed connection


def test_unphysical_coupling_rejected():
    with pytest.raises(ValueError):
        emc.parallel_coupled_inductance(L, L, L)


def test_impedance_and_time_constant():  # TS-EMC-04
    l_eq = L / 2
    z = emc.impedance(R_BANK, l_eq, 10e3)
    assert abs(z) == pytest.approx(math.hypot(0.6, 2 * math.pi * 10e3 * 1e-6))
    assert emc.time_constant(R_BANK, l_eq) == pytest.approx(1.667e-6, rel=1e-3)


def test_turnoff_energy_scales_with_i_squared():  # TS-EMC-06
    assert emc.turnoff_energy(1e-6, 37.7) == pytest.approx(0.5 * 1e-6 * 37.7**2)
    assert emc.turnoff_energy(1e-6, 37.7) < 1e-3  # sub-mJ per cell for ~1 uH: TVS sizing input (ADR-0004)
