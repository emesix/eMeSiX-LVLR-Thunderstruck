"""TS-DIAG-TOPO-01..05: patch-panel topology identifiability."""

import random

import pytest

from thunderstruck import topology as t

CURRENT_ONLY = t.TestSetup(q_v=1e9)  # voltage readings ignored (pessimistic)


def test_sp_network_counts_match_known_sequence():
    # OEIS A006351: series-parallel networks with n labeled edges
    assert [t.count_sp(n) for n in range(1, 6)] == [1, 2, 8, 52, 472]


def test_structured_mask_family_size():
    assert len(t.structured_masks(10)) == 22
    assert len(t.all_masks(10)) == 1024


@pytest.mark.parametrize("ts", [t.TestSetup(), CURRENT_ONLY], ids=["V+I", "I-only"])
@pytest.mark.parametrize("n", [3, 4])
def test_exhaustive_small_n_all_configs_distinguishable(n, ts):
    # every wired subset, every SP structure, every orientation
    assert t.indistinguishable_classes(n, t.all_masks(n), ts) == []
    assert t.indistinguishable_classes(n, t.structured_masks(n), ts) == []


@pytest.mark.parametrize("ts", [t.TestSetup(), CURRENT_ONLY], ids=["V+I", "I-only"])
def test_n5_structures_distinguishable_with_22_style_masks(ts):
    assert t.indistinguishable_classes(5, t.structured_masks(5), ts, orientations=False) == []


def test_series_order_is_canonicalised_because_it_is_electrically_irrelevant():
    a = ("S", (("C", 0), ("C", 1), ("C", 2)))
    b = ("S", (("C", 2), ("C", 0), ("C", 1)))
    assert t.canon(a) == t.canon(b)


def test_bypass_wire_is_indistinguishable_from_unwired_cell():
    bypassed = t.Config(("S", (("C", 0), ("P", (("C", 1), ("W",))))), ((0, 1), (1, 1)))
    unwired = t.Config(("C", 0), ((0, 1),))
    assert t.signature(bypassed, t.all_masks(2), 2) == t.signature(unwired, t.all_masks(2), 2)


def test_wire_across_the_source_is_visible_on_ch11():
    shorted = t.Config(("P", (("C", 0), ("W",))), ((0, 1),))
    unwired = t.Config(None, ())
    assert t.signature(shorted, [0, 1], 1) != t.signature(unwired, [0, 1], 1)


@pytest.mark.parametrize("ts", [t.TestSetup(), CURRENT_ONLY], ids=["V+I", "I-only"])
def test_n10_single_patch_errors_detected_by_22_masks(ts):
    rng = random.Random(2026)
    masks = t.structured_masks(10)
    for _ in range(25):
        cfg = t.random_config(10, rng, p_unwired=0.1)
        assert t.undetected_patch_errors(cfg, 10, masks, ts) == [], t.describe(cfg)
