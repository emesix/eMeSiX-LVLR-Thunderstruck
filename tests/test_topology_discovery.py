"""FEAT-001: active topology discovery with the LC200 switches (open-switch detection, dependency matrix)."""

import pytest

from thunderstruck.topology import (
    Config,
    canon,
    dependency_matrix,
    open_cell_voltages,
    series_branches,
    strings_config,
    structured_masks,
)

N = 10


def C(k):
    return ("C", k)


def cfg(net):
    net = canon(net)
    cells = sorted(_cells(net))
    return Config(net, tuple((k, 1) for k in cells))


def _cells(node):
    return {node[1]} if node[0] == "C" else set().union(*(_cells(c) for c in node[1]))


def S(*xs):
    return ("S", tuple(xs))


def P(*xs):
    return ("P", tuple(xs))


ALL = range(N)
TEN_SERIES = cfg(S(*map(C, ALL)))  # 1P10S, 6 ohm
TWO_STRINGS_OF_FIVE = cfg(P(S(*map(C, range(5))), S(*map(C, range(5, 10)))))  # 1.5 ohm
FIVE_GROUPS_OF_TWO_PARALLEL = cfg(S(*(P(C(2 * i), C(2 * i + 1)) for i in range(5))))  # also 1.5 ohm
TEN_PARALLEL = cfg(P(*map(C, ALL)))  # 10P1S, 0.06 ohm


def test_ten_in_series_is_one_branch():
    assert series_branches(dependency_matrix(TEN_SERIES, N)) == [frozenset(ALL)]


def test_open_cell_in_series_sees_full_source_voltage():  # the open-switch principle
    v = open_cell_voltages(TEN_SERIES, N)
    assert all(x == pytest.approx(5.0, abs=0.05) for x in v)


def test_two_strings_of_five_found():
    assert series_branches(dependency_matrix(TWO_STRINGS_OF_FIVE, N)) == [frozenset(range(5)), frozenset(range(5, 10))]


def test_same_resistance_different_nesting_is_distinguished():
    """'5S2P' is ambiguous: P(S5, S5) and S(P2 x5) are both 1.5 ohm but have different dependencies."""
    a = dependency_matrix(TWO_STRINGS_OF_FIVE, N)
    b = dependency_matrix(FIVE_GROUPS_OF_TWO_PARALLEL, N)
    assert a != b
    assert all(len(g) == 1 for g in series_branches(b))  # parallel partner keeps carrying current


def test_parallel_cells_are_independent():
    d = dependency_matrix(TEN_PARALLEL, N)
    assert not any(any(row) for row in d)


def test_discovery_uses_only_masks_from_the_standard_set():
    full = 2**N - 1
    used = {full, *(full ^ (1 << k) for k in range(N))}
    assert used <= set(structured_masks(N))  # no extra test time beyond ADR-0005's 22 masks


def test_strings_config_matches_hand_built_networks():
    assert strings_config(1, 10).net == TEN_SERIES.net
    assert strings_config(2, 5).net == TWO_STRINGS_OF_FIVE.net
    assert strings_config(10, 1).net == TEN_PARALLEL.net
