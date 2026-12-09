"""SFA: resistor winding-to-frame fault, all MOSFETs OFF, with normal external earth connections (model only)."""

import pytest

from thunderstruck.safety import MINUS, PLUS, Condition, fault_path, fet_ends_orientation, sfa_table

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
