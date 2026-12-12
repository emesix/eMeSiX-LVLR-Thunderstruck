"""HW-10 / TS-THERM-05: adiabatic heatsink budget, heat spreading, HiCap pulse (model; only the mass is measured)."""

from dataclasses import replace

import pytest

from thunderstruck import power, thermal
from thunderstruck.params import HICAP, Heatsink


def test_heatsink_capacity_from_measured_mass():
    assert Heatsink().c_th == pytest.approx(1980)


@pytest.mark.parametrize(
    "energy,rise",
    [(2e3, 1.01), (6e3, 3.03), (10e3, 5.05), (12636, 6.38), (20736, 10.47), (17280, 8.73), (25600, 12.93)],
)
def test_adiabatic_heatsink_rise(energy, rise):  # handover table + AUDIT-001 #1 example (was 6.4 K at 3 kg)
    assert thermal.adiabatic_rise(energy) == pytest.approx(rise, abs=0.01)


def test_pulse_heat_spreads_only_15_to_21_mm():  # the whole 2.2 kg does not take part in one pulse
    hs = Heatsink()
    assert thermal.diffusion_length(5.64, hs.alpha_cast) == pytest.approx(0.015, abs=0.0005)
    assert thermal.diffusion_length(5.64, hs.alpha_extruded) == pytest.approx(0.021, abs=0.0005)


def test_ideal_rc_profile_matches_handover():
    p = thermal.capacitor_pulse(14.4, 9.0, replace(HICAP, esr=0.0), r_load=0.06)
    assert p["i0"] == pytest.approx(240) and p["tau"] == pytest.approx(12.0)
    assert p["t_end"] == pytest.approx(5.64, abs=0.01)
    assert p["energy"] == pytest.approx(12636)
    assert p["e_load"] / 20 == pytest.approx(632, abs=1)  # per resistor
    assert p["e_load"] / 20 / p["t_end"] == pytest.approx(112, abs=1)  # mean 1.12 x nameplate over the pulse


def test_rc_profile_with_switch_esr_and_cable():  # ESR 2 mOhm ASSUME, cable 2 mOhm ASSUME, RDS(on) hot design max
    r_cells = power.path_resistance() / 10
    p = thermal.capacitor_pulse(14.4, 9.0, HICAP, r_load=0.06, r_other=r_cells - 0.06 + 2e-3)
    assert p["i0"] == pytest.approx(222, abs=1)
    assert p["tau"] == pytest.approx(12.97, abs=0.01)
    assert p["t_end"] == pytest.approx(5.69, abs=0.01)
    assert p["energy"] == pytest.approx(12112, abs=5)
    assert p["e_load"] / 20 == pytest.approx(560, abs=1)


def test_min_pulse_interval_is_energy_over_cooling():
    assert thermal.min_pulse_interval(12636, 300.0) == pytest.approx(42.1, abs=0.1)  # example cooling, not measured


@pytest.mark.parametrize(
    "v,i,p_tot,p_res",
    [
        (9, 150, 1350, 67.5),
        (10, 166.7, 1667, 83.3),
        (12, 200, 2400, 120),
        (12.6, 210, 2646, 132.3),
        (14.4, 240, 3456, 172.8),
        (16, 266.7, 4267, 213.3),
    ],
)
def test_handover_10p1s_load_table(v, i, p_tot, p_res):  # 20 x 1.2 ohm parallel = 10P1S, resistors only
    r = 1.2 / 20
    assert v / r == pytest.approx(i, abs=0.05)
    assert v**2 / r == pytest.approx(p_tot, abs=0.5)
    assert v**2 / r / 20 == pytest.approx(p_res, abs=0.05)


def test_10p1s_with_switch_resistance_at_16v():
    r = power.path_resistance() / 10  # 0.6 ohm + 2 x 4 mOhm + 0.5 mOhm per cell
    assert 16 / r == pytest.approx(263, abs=0.5)


def test_stuck_cell_at_14v4_vs_a_normal_pulse_per_resistor():  # HDA-04 seen per resistor
    e_full = 0.5 * HICAP.c * 14.4**2
    assert e_full == pytest.approx(20736)
    assert (e_full / 2) / (12636 / 20) == pytest.approx(16.4, abs=0.05)  # one stuck pair vs 632 J per resistor
    assert e_full / 20 == pytest.approx(1037, abs=1)  # "all healthy cells on": full discharge spread over 20


def test_hw001_disconnect_and_fet_numbers():  # HW-001 §3 and §6
    i_10p1s = 16 / (power.path_resistance() / 10)
    assert i_10p1s / 32.0 == pytest.approx(8.2, abs=0.05)  # GHX5-32P: 8 x I_th
    assert 16 / 1.5 <= 25.0 and 16 / 6.0 <= 25.0  # 2P5S / 1P10S within I_e
    assert 16 / 0.24 > 25.0  # 5P2S is not
    assert pytest.approx(1.43, abs=0.01) == 26.7**2 * 2e-3  # W per FET, selected part ~2 mOhm
