"""ADR-0010: active topology verification with non-ideal hardware (model evidence only, not hardware proof)."""

import pytest

from thunderstruck import topology as tp
from thunderstruck.safety import fet_ends_orientation
from thunderstruck.verification import (
    STANDARD,
    Hardware,
    Tolerance,
    all_on_mask,
    monte_carlo,
    string_patch_faults,
)


@pytest.mark.parametrize("name", list(STANDARD))
def test_standard_masks_verify_correct_wiring_and_catch_every_single_fault(name):
    r = monte_carlo(name, builds=8)
    assert r["false_rejects"] == 0
    assert r["missed"] == []


def test_all_on_alone_misses_bridge_between_balanced_strings():
    """Equal strings have equipotential midpoints: a bridge carries no current until a cell is opened."""
    assert any("bridge" in m for m in monte_carlo("2P5S", builds=3, masks=all_on_mask(10))["missed"])


def test_all_on_alone_misses_wrong_string_in_10p1s():
    assert any("wrong string" in m for m in monte_carlo("10P1S", builds=3, masks=all_on_mask(10))["missed"])


def test_bypass_and_missing_cell_are_electrically_indistinguishable():
    """ADR-0005 class 2: both are detected as faults, but cannot be told apart from each other."""
    faults = dict(string_patch_faults(2, 5))
    masks = tp.structured_masks(10)
    assert tp.signature(faults["bypassed CH03"], masks, 10) == tp.signature(faults["missing CH03"], masks, 10)


def test_mosfet_leakage_up_to_1ma_does_not_break_verification():
    r = monte_carlo("1P10S", builds=5, hw=Hardware(i_dss_max=1e-3))
    assert r["false_rejects"] == 0 and r["missed"] == []


def test_tolerance_must_exceed_measurement_noise():
    """With sigma_i = 80 mA a 0.2 A window rejects good wiring; the window has to scale to ~5 sigma."""
    noisy = Hardware(sigma_i=0.08, offset_i=0.0)
    assert monte_carlo("2P5S", builds=10, hw=noisy)["false_rejects"] > 5
    assert monte_carlo("2P5S", builds=10, hw=noisy, tol=Tolerance(abs_i=0.4))["false_rejects"] == 0


@pytest.mark.parametrize("name", ["1P10S", "2P5S", "5P2S"])
def test_orientation_rule_configuration_verifies_and_catches_faults(name):  # REVIEW-002 M6, TS-SAFE-07
    p, s = STANDARD[name]
    r = monte_carlo(name, builds=5, orient=fet_ends_orientation(p, s))
    assert r["false_rejects"] == 0 and r["missed"] == []


def test_default_orientation_is_rejected_when_the_rule_is_expected():
    """A patch in default orientation must fail verification against the FET-ends rule (first cell reversed)."""
    p, s = STANDARD["2P5S"]
    faults = dict(string_patch_faults(p, s, fet_ends_orientation(p, s)))
    assert "reversed CH01" in faults  # = default orientation of cell 1: covered by the reversed-cell fault set


def test_fixed_channel_offsets_need_auto_zero():  # REVIEW-002 M6
    """+-160 mA fixed offsets reject every good build without auto-zero; the all-OFF mask removes them."""
    assert monte_carlo("2P5S", builds=5, auto_zero=False)["false_rejects"] == 5
    r = monte_carlo("2P5S", builds=5)
    assert r["false_rejects"] == 0 and r["missed"] == []


@pytest.mark.parametrize("name", list(STANDARD))
def test_rev_a_divider_impedance_keeps_verification_intact(name):  # O-11, HW-002: 2 x (1 M + 51 k) across an open cell
    r = monte_carlo(name, builds=6, hw=Hardware(r_div=2.1e6, i_dss_max=100e-6))
    assert r["false_rejects"] == 0
    assert r["missed"] == []
