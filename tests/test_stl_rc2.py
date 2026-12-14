"""HW-013 §10: the 1:1 STL set agrees with the design numbers; ten modules fit and cannot be bridged to each other."""

import importlib
import math
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"
sys.path.insert(0, str(TOOLS))
M = importlib.import_module("mech_rev_a")
CM = importlib.import_module("config_modes")
PN = importlib.import_module("panel_rc2")
S = importlib.import_module("stack_study")
ST = importlib.import_module("stl_rc2")
OUT = ST.OUT


def _bbox(name):
    return M.bbox(M.read_stl(OUT / f"lc200-rc2_{name}.stl"))


def test_stack_heights_match_the_stack_study():
    assert pytest.approx(27.3) == ST.Z_PWR
    assert pytest.approx(48.9) == ST.Z_CTRL
    assert ST.Z_CTRL + ST.PCB_T + S.HEIGHT["system_connector_and_plug"][0] == pytest.approx(60.5)
    assert pytest.approx(9.5) == ST.LID_Z - 60.5


def test_board_stls_sit_at_their_height():
    (x0, x1), (y0, y1), (z0, _) = _bbox("power")
    assert (x0, x1, y0, y1) == pytest.approx((0, ST.W, 0, ST.L), abs=1e-3)
    assert z0 == pytest.approx(ST.Z_PWR, abs=0.01)  # nothing below the power board (bottom side empty)
    (x0, x1), (y0, y1), (z0, z1) = _bbox("controller")
    assert (x0, x1, y0, y1) == pytest.approx((0, ST.W, 0, ST.L), abs=1e-3)
    assert ST.Z_CTRL - 1 < z0 < ST.Z_CTRL  # bottom-side parts of the controller, in the 20 mm gap
    assert z1 < ST.LID_Z


def test_frame_carries_the_power_board():
    (_, _), (_, _), (z0, z1) = _bbox("frame")
    assert z0 == pytest.approx(0.5) and z1 == pytest.approx(ST.Z_PWR)


def test_fixed_parts_stay_under_the_lid():
    """Everything but the bridge stem (it goes through the patch panel, HW-013 §8) stays under the 70 mm lid."""
    (_, _), (_, _), (_, z1) = _bbox("assembly")
    zb = ST.Z_CTRL + ST.PCB_T + 5  # bridge bar on the socket collar
    assert z1 == pytest.approx(zb + 6 + 22)
    assert zb + 6 < ST.LID_Z  # the bar itself fits under the lid


def test_provisional_parts_are_marked():
    names = [p.name for p in OUT.glob("*.stl")]
    assert "lc200-rc2_provisional_VOORLOPIG.stl" in names and "lc200-rc2_lid_VOORLOPIG.stl" in names
    assert "VOORLOPIG" in (OUT / "provisional_VOORLOPIG.scad").read_text().splitlines()[0]


def test_ten_modules_fit_the_heatsink():
    mods = PN.layout()
    assert len(mods) == 10
    for m in mods:
        x0, y0, x1, y1 = m["rect"]
        assert x0 >= 0 and x1 <= PN.HS_L and y0 >= 0 and y1 <= PN.HS_W, m["name"]
    g = PN.gaps(mods)
    assert g["x"] == pytest.approx((PN.HS_L - 2 * ST.L - 2 * ST.W) / 5)  # 7.0
    assert g["y"] > 0


def test_no_bridge_between_two_modules():  # HW-013 §8: no terminal pair of different modules at the bridge pitch
    mods = PN.layout()
    assert PN.cross_module_pairs(mods) == []
    assert PN.min_terminal_distance(mods) > CM.BRIDGE_PITCH + 20


def test_only_one_bridgeable_pair_per_module():
    for m in PN.layout():
        t = m["terminals"]
        assert math.dist(t["A"], t["B"]) == pytest.approx(CM.BRIDGE_PITCH)
        assert abs(math.dist(t["B"], t["L"]) - CM.BRIDGE_PITCH) > CM.PITCH_TOL
        assert abs(math.dist(t["A"], t["L"]) - CM.BRIDGE_PITCH) > CM.PITCH_TOL


def test_numbers_in_hw013_section_10():
    mods = PN.layout()
    assert round(PN.min_terminal_distance(mods), 1) == 45.8
    g = PN.gaps(mods)
    assert round(g["x"], 1) == 7.0 and round(g["y"], 1) == 1.7
    BR = importlib.import_module("bracket_rc2")
    _, _, r, depth = BR.tower_pocket()
    assert (r, depth, BR.TOP_T - depth) == (5.75, 4.0, 2.0)


def _manifest():
    import json

    return json.loads((OUT / "MANIFEST.json").read_text())


def test_stl_set_is_generated_from_the_current_sources():
    """Revision check: regenerate (stl_rc2.py) when a source changes; the manifest hashes say which version."""
    import hashlib

    root = Path(__file__).resolve().parents[1]
    m = _manifest()
    assert m["sources"], "no sources in the manifest"
    for rel, sha in m["sources"].items():
        assert hashlib.sha256((root / rel).read_bytes()).hexdigest() == sha, f"{rel} changed: run stl_rc2.py"
    for rel, info in m["outputs"].items():
        assert hashlib.sha256((OUT / rel).read_bytes()).hexdigest() == info["sha256"], rel


def test_print_parts_lie_flat_and_keep_their_lengths():
    m = _manifest()["outputs"]
    gap = S.HEIGHT["board_gap"][0]
    for rel, info in m.items():
        if rel.startswith("print/") and rel.endswith(".stl"):
            assert info["bbox_mm"][2][0] == pytest.approx(0, abs=1e-3), rel  # on the bed
    assert m["print/print_towers-3x_VOORLOPIG.stl"]["bbox_mm"][2][1] == pytest.approx(gap)  # 20 mm, REQ
    assert m["print/print_standoffs-4x_ASSUME.stl"]["bbox_mm"][2][1] == pytest.approx(gap)
    assert m["print/print_b2b-bodies_VOORLOPIG.stl"]["bbox_mm"][2][1] == pytest.approx(S.BCS_BODY)
    for board in ("power", "controller"):
        (x0, x1), (y0, y1), _ = m[f"print/print_{board}-board.stl"]["bbox_mm"]
        assert (x1 - x0, y1 - y0) == (pytest.approx(ST.W), pytest.approx(ST.L))


def test_standoffs_sit_on_the_mount_holes_of_both_boards():
    assert ST.mount_holes("power") == ST.mount_holes("controller")
    assert ST.mount_holes("power") == [(8.0, 10.25), (8.0, 72.25), (42.0, 10.25), (42.0, 72.25)]


def test_unchosen_parts_are_marked_voorlopig():
    names = set(_manifest()["outputs"])
    for part in ("towers-3x", "banana-bridge-set", "b2b-bodies", "lid"):
        assert f"print/print_{part}_VOORLOPIG.stl" in names


PRINTABLE = [
    *sorted((OUT / "print").glob("*.stl")),
    *sorted(OUT.glob("lc200-rc2_placement-jig*.stl")),
    *sorted(ST.BR.OUT.glob("lc200-rc2_*.stl")),
]


@pytest.mark.parametrize("path", PRINTABLE, ids=lambda p: p.name)
def test_printable_stls_are_closed_manifolds(path):
    """Slicers (Bambu Studio, PrusaSlicer) reject or 'repair' meshes with open or shared edges: every edge of a
    printable part belongs to exactly two triangles, in opposite directions."""
    edges = {}
    for tri in M.read_stl(path):
        v = [tuple(round(c, 4) for c in p) for p in tri]
        if len(set(v)) < 3:  # zero-area sliver from float32 rounding: slicers drop these
            continue
        for a, b in ((v[0], v[1]), (v[1], v[2]), (v[2], v[0])):
            edges[(a, b)] = edges.get((a, b), 0) + 1
    bad = [e for e, n in edges.items() if n != 1 or edges.get((e[1], e[0])) != 1]
    assert not bad, f"{len(bad)} non-manifold edges, e.g. {bad[:2]}"


def test_mockup_stack_is_both_boards_on_the_standoffs_without_links():
    (x0, x1), (y0, y1), (z0, z1) = M.bbox(M.read_stl(OUT / "print" / "print_mockup-board-stack.stl"))
    assert (x0, x1, y0, y1, z0) == pytest.approx((0, ST.W, 0, ST.L, 0), abs=1e-3)  # power board flat on the bed
    ctrl_top = ST.Z_CTRL - ST.Z_PWR + ST.PCB_T
    assert z1 == pytest.approx(ctrl_top + ST.BODIES["controller"]["PS401"], abs=0.01)  # nothing above PS401
    src = ST.mockup_stack_scad("", "")
    assert src.count("$fn=6") == 4  # four M3 standoffs only: towers, B2B and banana set are not in the stack
