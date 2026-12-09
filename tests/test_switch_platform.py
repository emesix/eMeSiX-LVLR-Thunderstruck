"""ADR-0009: load parameters are checked against the switch PCB limits, not hard-coded."""

import pytest

from thunderstruck.switch_platform import LC200, Load, SwitchRating, check


def test_lc200_fits_the_switch_with_documented_limits():
    r = check(LC200)
    assert r["violations"] == []
    assert r["i_cont"] == pytest.approx((200 / 0.6) ** 0.5)  # 18.3 A thermal ceiling of the cartridge
    assert r["i_peak"] == pytest.approx(16 * 2**0.5 / 0.57, rel=1e-3)  # 39.7 A with -5 % resistance
    assert any("duty-limited" in s for s in r["limits"])  # 16 V into 0.6 ohm = 427 W > 200 W
    assert any("pulse qualification" in s for s in r["limits"])  # 28 A RMS > 25.6 A derated socket


def test_low_ohmic_custom_load_is_rejected():
    r = check(Load("custom 0.2 ohm", r=0.2, p_cont=500))
    assert any("measurement range" in v for v in r["violations"])


def test_high_ohmic_custom_load_is_fine():
    r = check(Load("custom 10 ohm", r=10, p_cont=50))
    assert r["violations"] == [] and r["limits"] == []


def test_limits_are_parameters_of_the_switch():
    weaker = SwitchRating(i_contact_rating=20.0)
    assert any("contact" in v for v in check(LC200, weaker)["violations"])
