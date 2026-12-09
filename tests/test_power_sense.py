"""TS-PWR-01..04, TS-MEAS-02..05 calculation references."""

import pytest

from thunderstruck import power, sense
from thunderstruck.params import Switch


def test_nominal_currents_match_requirements():  # TS-PWR-01
    assert power.nominal_dc_current() == pytest.approx(26.667, abs=1e-3)
    assert power.nominal_ac_peak_current() == pytest.approx(37.712, abs=1e-3)


def test_resistor_bank_is_the_continuous_thermal_ceiling():  # TS-PWR-03
    assert power.resistor_limited_continuous_current() == pytest.approx(18.257, abs=1e-3)


def test_losses_at_4_mohm_per_mosfet():  # TS-PWR-02
    p = power.cell_losses(26.7)
    assert p["fet_each"] == pytest.approx(2.852, abs=1e-3)
    assert p["shunt"] == pytest.approx(0.356, abs=1e-3)
    assert p["total"] == pytest.approx(6.060, abs=1e-3)
    assert power.cell_losses(18.257)["fet_each"] == pytest.approx(1.333, abs=1e-3)


def test_insertion_resistance_is_small_and_calibrated_out():  # TS-PWR-04
    assert power.insertion_fraction() == pytest.approx(0.0140, abs=1e-4)


@pytest.mark.parametrize(("i", "v"), [(-50, 0.400), (-26.7, 0.9825), (0, 1.65), (26.7, 2.3175), (50, 2.900)])
def test_ina181a2_transfer_table(i, v):  # TS-MEAS-02 (user table)
    assert sense.ina_out_v(i) == pytest.approx(v, abs=1e-4)


def test_current_lsb_and_range():  # TS-MEAS-03
    assert sense.current_lsb_a() == pytest.approx(0.0322, abs=1e-4)
    lo, hi = sense.current_range_a()
    assert lo == pytest.approx(-62.0, abs=0.1)
    assert hi == pytest.approx(62.0, abs=0.1)
    assert lo < -50 and hi > 50


def test_coarse_vds_path_is_defect_detection_only():  # TS-DIAG-02
    # +-30 V divider: 14.6 mV LSB -> 0.73 mOhm per LSB at 20 A, i.e. 18-37 % of a 2-4 mOhm RDS(on)
    assert sense.vds_lsb_v(30) == pytest.approx(0.01465, abs=1e-5)
    assert sense.rds_resolution_ohm(30, 20) == pytest.approx(0.732e-3, abs=1e-6)
    assert sense.rds_resolution_ohm(30, 20) / Switch().rds_hot_max > 0.15


def test_fine_vds_path_resolves_degradation():  # TS-DIAG-03
    # +-200 mV clamped range: ~4.9 uOhm per LSB at 20 A (quantisation only; offset/drift dominate)
    assert sense.rds_resolution_ohm(0.2, 20) == pytest.approx(4.88e-6, rel=1e-2)
    assert sense.rds_resolution_ohm(0.2, 20, oversample=16) == pytest.approx(1.22e-6, rel=1e-2)
    # fine input must survive the off state: 23 V AC peak + margin, 0.6 V clamp, <=0.5 mA
    assert sense.clamp_series_resistor(30, 0.6, 0.5e-3) == pytest.approx(58_800)
