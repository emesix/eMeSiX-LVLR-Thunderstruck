"""CDR-001 F-07: current uncertainty budget (model only)."""

import pytest

from thunderstruck.uncertainty import current_budget


def test_uncalibrated_offset_dominates_at_low_current():
    b = current_budget(0.0, calibrated=False)
    assert b["terms"]["ina_offset"] == pytest.approx(0.3)  # 150 uV / 0.5 mOhm: ~10 LSB
    assert b["terms"]["ina_offset"] > 9 * 0.0322


def test_uncalibrated_worst_case_at_20a_is_several_percent():
    b = current_budget(20.0, calibrated=False)
    assert 0.03 < b["worst"] / 20 < 0.06


def test_calibrated_20a_is_about_one_percent_worst_case_half_percent_rss():
    b = current_budget(20.0, calibrated=True)
    assert 0.009 < b["worst"] / 20 < 0.011
    assert b["rss"] / 20 < 0.006
    assert b["terms"]["ina_offset_drift"] == pytest.approx(0.08)  # 1 uV/K x 40 K / 0.5 mOhm: largest residual
    assert b["terms"]["shunt_tcr"] > b["terms"]["ina_gain_drift"]


def test_resolution_is_not_accuracy():
    b = current_budget(5.0, calibrated=True)
    assert b["worst"] > 0.0322  # even calibrated, worst case exceeds one LSB
