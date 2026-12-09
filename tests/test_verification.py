"""ADR-0010: active topology verification with non-ideal hardware (model evidence only, not hardware proof)."""

import pytest

from thunderstruck import topology as tp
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
    noisy = Hardware(sigma_i=0.08)
    assert monte_carlo("2P5S", builds=10, hw=noisy)["false_rejects"] > 5
    assert monte_carlo("2P5S", builds=10, hw=noisy, tol=Tolerance(abs_i=0.4))["false_rejects"] == 0
