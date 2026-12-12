"""SFA: resistor winding-to-frame fault, all MOSFETs OFF, with normal external earth connections (model only)."""

import pytest

from thunderstruck.safety import (
    EXCLUDED_SOURCES_REV_A,
    MINUS,
    PLUS,
    REF_TEST_ENERGY_PER_CELL,
    SOURCES,
    V_PEAK_MAX,
    Condition,
    arm_voltage_ok,
    fault_path,
    fet_ends_orientation,
    sfa_table,
    shared_dump_energy_per_cell,
    shorted_cell_stress,
    shorted_fet_conducts,
    single_cell_string_verdict,
    tvs_region,
)

TOPOLOGIES = [(1, 10), (2, 5), (5, 2), (10, 1)]
FLOATING_CHASSIS = [Condition(False, None), Condition(False, PLUS), Condition(False, MINUS)]


@pytest.mark.parametrize("p,s", TOPOLOGIES)
def test_floating_chassis_has_no_single_fault_path_in_any_topology(p, s):
    t = sfa_table(p, s)
    assert all(t[c] == [] for c in FLOATING_CHASSIS)


@pytest.mark.parametrize("p,s", TOPOLOGIES)
def test_earthed_chassis_without_earthed_dut_pole_is_safe(p, s):
    assert sfa_table(p, s)[Condition(True, None)] == []


@pytest.mark.parametrize("p,s", TOPOLOGIES)
def test_earthed_chassis_and_earthed_pole_bolted_short_at_resistor_facing_the_other_pole(p, s):
    """The resistor terminal sitting directly on DUT+ shorts via frame -> PE -> earthed DUT-: no FET in the path."""
    t = sfa_table(p, s)
    first_cells = [i * s for i in range(p)]
    assert t[Condition(True, MINUS)] == first_cells
    assert all(fault_path(p, s, k, Condition(True, MINUS)) == "bolted" for k in first_cells)
    assert t[Condition(True, PLUS)] == []  # fault ties DUT+ to an already earthed DUT+: no current


@pytest.mark.parametrize("p,s", [(1, 10), (2, 5), (5, 2)])
def test_fet_ends_orientation_makes_multi_cell_strings_single_fault_safe(p, s):
    t = sfa_table(p, s, fet_ends_orientation(p, s))
    assert all(v == [] for v in t.values())


def test_single_cell_strings_cannot_be_protected_by_orientation():
    t = sfa_table(10, 1, fet_ends_orientation(10, 1))
    assert t[Condition(True, MINUS)] == list(range(10))


@pytest.mark.parametrize("loc", ["A", "M", "B"])
@pytest.mark.parametrize("p,s", TOPOLOGIES)
def test_floating_chassis_is_safe_for_every_frame_fault_location(p, s, loc):  # decision O-24
    t = sfa_table(p, s, location=loc)
    assert all(t[c] == [] for c in FLOATING_CHASSIS)


def test_thermal_pad_fault_defeats_orientation_rule_if_chassis_earthed():  # REVIEW-002 C2a
    p, s = 2, 5
    t = sfa_table(p, s, fet_ends_orientation(p, s), location="B")
    assert t[Condition(True, MINUS)] == [0, 5]
    assert fault_path(p, s, 0, Condition(True, MINUS), fet_ends_orientation(p, s), "B") == "bolted"


@pytest.mark.parametrize("n_series,conducts", [(1, True), (2, False), (5, False), (10, False)])
def test_shorted_fet_is_blocked_by_series_partner(n_series, conducts):  # REVIEW-002 C1
    assert shorted_fet_conducts(n_series) is conducts


def _by_name(fn, **kw):
    return {src.name.split()[0]: fn(src, **kw) for src in SOURCES}


def test_shorted_cell_stress_with_the_users_real_sources():
    by = _by_name(shorted_cell_stress)
    assert by["lab"]["p"] == pytest.approx(60.0)  # 10 A limit: harmless
    assert by["car"]["overload"] and by["car"]["p"] == pytest.approx(12.6**2 / 0.6)  # 265 W, minutes-scale
    assert by["HiCap"]["overload"] and by["HiCap"]["p"] == pytest.approx(16.0**2 / 0.6)  # 427 W at the start
    assert by["HiCap"]["self_terminating"] and by["HiCap"]["energy"] == pytest.approx(25600)


def test_single_cell_strings_are_source_dependent():  # HDA-04: TS-SAFE-05 vs TS-SAFE-11
    v = _by_name(single_cell_string_verdict)
    assert v == {"lab": "permitted", "car": "refused", "HiCap": "open"}
    hicap = next(s for s in SOURCES if s.name.startswith("HiCap"))
    assert single_cell_string_verdict(hicap, e_cell_max=30e3) == "permitted"
    assert single_cell_string_verdict(hicap, e_cell_max=10e3) == "refused"


def test_hicap_into_one_stuck_cell_is_far_beyond_a_normal_test():  # HDA-04: "binnen het pulsdoel" withdrawn
    hicap = next(s for s in SOURCES if s.name.startswith("HiCap"))
    assert pytest.approx(1728) == REF_TEST_ENERGY_PER_CELL
    assert hicap.energy / REF_TEST_ENERGY_PER_CELL > 14  # whole charge into one cell: ~15x a normal test
    dump = shared_dump_energy_per_cell(hicap)  # proposal: switch all healthy cells on
    assert dump == pytest.approx(2560) and dump < 1.5 * REF_TEST_ENERGY_PER_CELL
    with pytest.raises(ValueError):
        shared_dump_energy_per_cell(next(s for s in SOURCES if s.name.startswith("car")))


def test_arm_check_separates_dc_rms_and_peak():  # HDA-06, TS-SAFE-10
    assert pytest.approx(22.63, abs=0.01) == V_PEAK_MAX
    assert arm_voltage_ok(16.0, 16.0, 16.0)  # DC at the limit, either polarity
    assert arm_voltage_ok(-16.0, 16.0, -16.0)
    assert not arm_voltage_ok(20.0, 20.0, 20.0)  # DC 20 V: peak below 22.6 V, still refused on the DC limit
    assert arm_voltage_ok(0.0, 16.0, 16.0 * 2**0.5)  # 16 V RMS sine
    assert not arm_voltage_ok(0.0, 14.0, 14.0 * 1.8)  # distorted AC: RMS fine, peak 25.2 V refused
    assert all(not arm_voltage_ok(s.v, s.v, s.v) for s in EXCLUDED_SOURCES_REV_A)  # 24 V charger


def test_tvs_regions_standoff_breakdown():  # HDA-06
    assert tvs_region(V_PEAK_MAX) == "stand-off"  # 3.4 V margin to V_RWM (VERIFY)
    assert tvs_region(27.0) == "leakage unspecified"
    assert tvs_region(30.0) == "conducting"  # lab supply knob left at 30 V
    assert tvs_region(-60.0) == "conducting"


def test_price_of_keeping_the_battery_out_of_10p1s():  # HDA-04 numbers in SFA-001
    r_cell, v_bat, c = 0.6, 12.6, 200.0
    assert v_bat / (r_cell * 2 / 5) == pytest.approx(52.5)  # 5P2S: 0.24 ohm
    assert v_bat / (r_cell / 10) == pytest.approx(210.0)  # 10P1S: 0.06 ohm
    assert v_bat**2 / (r_cell / 10) == pytest.approx(2646)  # "all cells on" with the battery: 2.6 kW, no end
    assert r_cell * c == pytest.approx(120.0)  # HiCap into one stuck cell
    assert (r_cell / 10) * c == pytest.approx(12.0)  # HiCap shared over 10 cells
