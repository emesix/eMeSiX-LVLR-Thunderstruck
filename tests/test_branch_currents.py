"""HW-004 (RSP): local currents per cell for every valid configuration; copper and FET-cooling arithmetic."""

import pytest

from thunderstruck import branch_currents as B


def test_cell_minimum_resistance_uses_marked_tolerance_and_cold_switch():
    # 1.2 ohm -5 % = 1.14 ohm, two in parallel 0.57 ohm, + 2 x 0.7 mOhm + 0.5 mOhm
    assert B.CELL.r_cell_min == pytest.approx(0.5719)


@pytest.mark.parametrize(
    ("n", "m", "i_cell", "i_busbar"),
    [(10, 1, 27.98, 279.8), (5, 2, 13.99, 69.9), (2, 5, 5.60, 11.2), (1, 10, 2.80, 2.80)],
)
def test_local_currents_per_configuration_at_16v(n, m, i_cell, i_busbar):
    c = B.local_currents(n, m, 16.0)
    assert c["cell"] == pytest.approx(i_cell, abs=0.01)
    assert c["busbar"] == pytest.approx(i_busbar, abs=0.1)
    assert c["resistor"] == pytest.approx(c["cell"] / 2)


@pytest.mark.parametrize(("n", "m"), B.VALID_TOPOLOGIES)
def test_no_mask_or_transition_exceeds_the_single_cell_bound(n, m):
    """Brute force over all 1024 masks: partial switching never raises one cell above V / R_cell_min."""
    for v in (B.V_DC_MAX, B.V_PEAK_MAX):
        assert B.max_cell_current_any_mask(n, m, v) <= B.max_cell_current_bound(v) * (1 + 1e-12)


def test_cell_bound_dc_and_ac_peak():  # corrects 'max 26.7 A / 37.7 A' (nominal) in ADR-0007 §3
    assert B.max_cell_current_bound(16.0) == pytest.approx(27.98, abs=0.01)
    assert B.max_cell_current_bound(B.V_PEAK_MAX) == pytest.approx(39.57, abs=0.01)
    nominal = 16.0 / 0.6  # the nominal value that the docs called "max"
    assert nominal == pytest.approx(26.67, abs=0.01)


def test_resistor_bound_holds_with_an_open_partner():
    assert B.max_resistor_current_bound(16.0) == pytest.approx(14.04, abs=0.01)
    assert B.max_resistor_current_bound(B.V_PEAK_MAX) == pytest.approx(19.85, abs=0.01)


def test_cell_never_carries_the_bank_current():  # the sync worry: 263 A on a local cell
    bank = B.local_currents(10, 1, 16.0)["busbar"]
    assert B.max_cell_current_bound(B.V_PEAK_MAX) < bank / 7


def test_off_cell_in_a_string_blocks_the_full_voltage():  # series transition: voltage stress, not current
    assert B.off_cell_voltage_in_string(B.V_PEAK_MAX, 10) == pytest.approx(22.63, abs=0.01)
    assert B.V_PEAK_MAX < 26.0  # below the SMCJ26CA stand-off (TS-SAFE-10)


def test_copper_trace_resistance_1oz_vs_2oz():
    r1 = B.trace_resistance(0.08, 0.015, B.OZ_THICKNESS[1])
    r2 = B.trace_resistance(0.08, 0.015, B.OZ_THICKNESS[2])
    assert r1 == pytest.approx(2.62e-3, rel=0.01)
    assert r2 == pytest.approx(r1 / 2)
    assert 28.0**2 * r1 == pytest.approx(2.05, abs=0.02)  # W in 80 mm x 15 mm of 1 oz: more than one FET


def test_ipc2221_orientation_widths():
    assert B.ipc2221_width(28.0, 20.0, B.OZ_THICKNESS[1]) * 1e3 == pytest.approx(19.5, abs=0.3)
    assert B.ipc2221_width(28.0, 20.0, B.OZ_THICKNESS[2]) * 1e3 == pytest.approx(9.8, abs=0.2)


def test_thermal_via_and_pad_arithmetic():
    assert B.via_thermal_resistance() == pytest.approx(163, abs=1)  # 0.3 mm drill, 25 um plating, 1.6 mm
    assert B.via_array_resistance(50) == pytest.approx(3.26, abs=0.02)
    assert B.pad_thermal_resistance(0.3e-3, 2.0, 1e-4) == pytest.approx(1.5)  # ASSUME pad 0.3 mm, 2 W/mK, 1 cm^2


def test_fet_loss_at_cell_bound():
    i = B.max_cell_current_bound(16.0)
    assert B.fet_loss(i, 2.0e-3) == pytest.approx(1.57, abs=0.01)
    assert B.fet_loss(i, 3.8e-3) == pytest.approx(2.97, abs=0.01)  # TS-PWR-02 design target, p_fet 3 W


def test_doc_numbers_hw004():  # HW-004 §3 and §5
    r_both = B.trace_resistance(0.08, 0.015, B.OZ_THICKNESS[2]) / 2
    assert r_both == pytest.approx(0.66e-3, abs=0.01e-3)
    assert 28.0**2 * r_both == pytest.approx(0.51, abs=0.01)
    assert 10 * 2 * B.fet_loss(B.max_cell_current_bound(16.0), 2.0e-3) == pytest.approx(31.3, abs=0.2)  # ~32 W
