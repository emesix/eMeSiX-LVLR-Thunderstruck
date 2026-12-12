"""HW-05/06: rectangle nesting of 20 resistors / 10 LC200 cartridges on the 300 x 170 mm heatsink (dims VERIFY)."""

import pytest

from thunderstruck import layout as lay


def test_handover_21_positions_reproduced():  # orthogonal, 3 mm gaps, no edge zone
    assert lay.orthogonal(gap_side=3, gap_end=3, margin=0)["along"] == 21
    assert lay.body_area_fraction(20) == pytest.approx(0.494, abs=0.001)


@pytest.mark.parametrize("margin,gap,expected", [(0, 3, 21), (5, 2, 21), (3, 3, 18), (5, 5, 18), (10, 3, 18)])
def test_single_resistor_count_is_sensitive_to_edge_zone_and_gap(margin, gap, expected):
    assert lay.orthogonal(gap_side=gap, gap_end=gap, margin=margin)["along"] == expected


def test_lc200_pairing_turns_21_positions_into_9_cartridges():  # 7 rows per column: one orphan per column
    assert lay.orthogonal(gap_side=3, gap_end=3, margin=0, paired=True)["along"] == 9
    assert lay.mixed(gap_side=3, gap_end=3, margin=3, paired=True) == 9


def test_plain_rotated_grid_needs_an_edge_zone_below_2_mm():
    assert lay.orthogonal(gap_side=3, gap_end=3, margin=1.5, paired=True)["across"] == 12
    assert lay.orthogonal(gap_side=3, gap_end=3, margin=3, paired=True)["across"] == 6


@pytest.mark.parametrize("margin", [5, 8.5])
def test_interleaved_lugs_fit_ten_cartridges_with_a_real_edge_zone(margin):
    r = lay.interleaved_across(gap_side=3, margin=margin)
    assert r == {"resistors": 22, "modules": 10}


def test_interleaved_lugs_need_153_mm_width():  # 2 x 60 body + 3 x 11 lug
    assert lay.interleaved_across(margin=9)["modules"] == 0
