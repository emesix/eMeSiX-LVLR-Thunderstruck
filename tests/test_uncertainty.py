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


def test_calibrated_20a_budget_after_review_002():
    """REVIEW-002 M5: with REF and ADC drift and self-heating added, ~1.6 % worst case / 0.7 % RSS at 20 A."""
    b = current_budget(20.0, calibrated=True)
    assert 0.015 < b["worst"] / 20 < 0.017
    assert b["rss"] / 20 < 0.0075


def test_offset_drift_dominates_so_auto_zero_while_off_pays():
    """REF drift + INA offset drift ~160 mA: a cell can re-measure its zero whenever its FETs are OFF (no BOM)."""
    t = current_budget(20.0, calibrated=True)["terms"]
    offset = t["ref_drift"] + t["ina_offset_drift"]
    assert offset > 0.15
    assert offset > max(v for k, v in t.items() if k not in ("ref_drift", "ina_offset_drift"))


def test_resolution_is_not_accuracy():
    b = current_budget(5.0, calibrated=True)
    assert b["worst"] > 0.0322  # even calibrated, worst case exceeds one LSB
