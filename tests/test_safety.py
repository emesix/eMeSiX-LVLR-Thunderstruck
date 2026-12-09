"""SFA: resistor winding-to-frame fault, all MOSFETs OFF, with normal external earth connections (model only)."""

import pytest

from thunderstruck.safety import (
    MINUS,
    PLUS,
    SOURCES,
    Condition,
    fault_path,
    fet_ends_orientation,
    sfa_table,
    shorted_cell_stress,
    shorted_fet_conducts,
    tvs_overvoltage,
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


def test_shorted_cell_stress_with_the_users_real_sources():
    by = {src.name.split()[0]: shorted_cell_stress(src) for src in SOURCES}
    assert by["lab"]["p"] == pytest.approx(60.0)  # 10 A limit: harmless
    assert by["charger"]["p"] == pytest.approx(9.6)
    assert by["car"]["overload"] and by["car"]["p"] == pytest.approx(12.6**2 / 0.6)  # 265 W, minutes-scale
    assert by["HiCap"]["self_terminating"] and by["HiCap"]["energy"] == pytest.approx(25600)


def test_tvs_overvoltage_from_misset_lab_supply():
    assert not tvs_overvoltage(16.0)
    assert tvs_overvoltage(30.0)  # lab supply knob left at 30 V
    assert tvs_overvoltage(60.0)
