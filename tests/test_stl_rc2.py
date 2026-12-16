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
BR = importlib.import_module("bracket_rc2")
parse = importlib.import_module("check_netlist").parse
OUT = ST.OUT


# HW-016 F-2: the J303 courtyard front sits 8.50 ahead of its contact row at board y 5.45: 3.05 past the top edge
SATA_OVERHANG = 8.50 - 5.45


def _bbox(name):
    return M.bbox(M.read_stl(OUT / f"lc200-rc2_{name}.stl"))


def test_stack_heights_match_the_stack_study():
    assert pytest.approx(27.3) == ST.Z_PWR
    assert pytest.approx(38.9) == ST.Z_CTRL  # HW-014: 10 mm gap (48.9 with 20 mm)
    top = ST.Z_CTRL + ST.PCB_T + max(v for v, _ in S.ABOVE_CONTROLLER.values())
    assert top == pytest.approx(S.stack_height()[0]) == pytest.approx(52.5)
    assert pytest.approx(17.5) == ST.LID_Z - top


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
    assert m["print/print_towers-3x_VOORLOPIG.stl"]["bbox_mm"][2][1] == pytest.approx(gap)  # 10 mm (HW-014)
    assert m["print/print_standoffs-4x_ASSUME.stl"]["bbox_mm"][2][1] == pytest.approx(gap)
    assert m["print/print_b2b-bodies_VOORLOPIG.stl"]["bbox_mm"][2][1] == pytest.approx(S.CES_BODY)
    for board, over in (("power", 0.0), ("controller", SATA_OVERHANG)):
        (x0, x1), (y0, y1), _ = m[f"print/print_{board}-board.stl"]["bbox_mm"]
        assert (x1 - x0, y1 - y0) == (pytest.approx(ST.W), pytest.approx(ST.L + over, abs=0.05))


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
    assert (x0, x1, z0) == pytest.approx((0, ST.W, 0), abs=1e-3)  # power board flat on the bed
    assert (y0, y1) == (pytest.approx(0, abs=1e-3), pytest.approx(ST.L + SATA_OVERHANG, abs=0.05))  # J303 overhang
    ctrl_top = ST.Z_CTRL - ST.Z_PWR + ST.PCB_T
    assert z1 == pytest.approx(ctrl_top + ST.BODIES["controller"]["PS401"], abs=0.01)  # nothing above PS401
    src = ST.mockup_stack_scad("", "")
    assert src.count("$fn=6") == 4  # four M3 standoffs only: towers, B2B and banana set are not in the stack


def _height_grid(tris, top: bool):
    """Per 1 mm cell: highest (top) or lowest point of the triangles touching it."""
    g = {}
    for t in tris:
        xs, ys, zs = zip(*t, strict=True)
        z = max(zs) if top else min(zs)
        for ix in range(math.floor(min(xs)), math.ceil(max(xs))):
            for iy in range(math.floor(min(ys)), math.ceil(max(ys))):
                k = (ix, iy)
                g[k] = max(g.get(k, -1e9), z) if top else min(g.get(k, 1e9), z)
    return g


def test_parts_in_the_gap_match_the_stack_budget():  # HW-014 §3
    top_p = ST.Z_PWR + ST.PCB_T
    hp = {k: v - top_p for k, v in _height_grid(M.read_stl(OUT / "lc200-rc2_power.stl"), True).items() if v > top_p}
    dc = {k: ST.Z_CTRL - v for k, v in _height_grid(M.read_stl(OUT / "lc200-rc2_controller.stl"), False).items()}
    dc = {k: v for k, v in dc.items() if v > 0}
    assert max(hp.values()) <= S.POWER_TOP_MAX  # KiCad models; RS101 (no model) is the 3.0 mm budget itself
    assert ST.BODIES["power"]["RS101"] == S.POWER_TOP_MAX
    assert max(dc.values()) <= S.CTRL_BOTTOM_MAX
    sys_y = ST.L - CM.BARRIER_Y  # controller SYS side (board y < BARRIER_Y) in assembly y
    assert max(v for (_, y), v in hp.items() if y >= sys_y) <= S.POWER_TOP_UNDER_SYS
    gap = ST.Z_CTRL - top_p
    assert gap - max(hp.get(k, 0) + dc.get(k, 0) for k in set(hp) | set(dc)) >= S.MECH_MARGIN


def _bottom_metal(refs_prefix):
    """Bottom-side pads of the power board: (ref, x0, y0, x1, y1) in board coordinates, square around each pad."""
    out = []
    for fp in parse(ST.PCBS["power"][0].read_text())[1:]:
        if not (isinstance(fp, list) and fp and fp[0] == "footprint"):
            continue
        ref = next((x[2] for x in fp if isinstance(x, list) and x[:2] == ["property", "Reference"]), "")
        if not ref.startswith(refs_prefix):
            continue
        at = next(x for x in fp if isinstance(x, list) and x[0] == "at")
        fx, fy = float(at[1]), float(at[2])
        th = math.radians(float(at[3])) if len(at) > 3 else 0.0
        for pad in (x for x in fp if isinstance(x, list) and x and x[0] == "pad"):
            layers = next(x for x in pad if isinstance(x, list) and x and x[0] == "layers")
            if not any(lay in ("B.Cu", "*.Cu") for lay in layers[1:]):
                continue
            pat = next(x for x in pad if isinstance(x, list) and x[0] == "at")
            size = next(x for x in pad if isinstance(x, list) and x[0] == "size")
            lx, ly = float(pat[1]), float(pat[2])
            px = fx + lx * math.cos(th) + ly * math.sin(th)
            py = fy - lx * math.sin(th) + ly * math.cos(th)
            h = max(float(size[1]), float(size[2])) / 2
            out.append((ref, px - h, py - h, px + h, py + h))
    return out


def _rect_gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0)
    dy = max(b[1] - a[3], a[1] - b[3], 0)
    return math.hypot(dx, dy)


def test_fin_reservation_sits_under_the_fets_and_clear_of_the_towers():  # HW-014 §4
    fz = ST.FIN_ZONE
    assert fz[1] < 56.0 < fz[3] and fz[0] < 18.4 and fz[2] > 31.6  # under both FET centres
    for ref, *r in _bottom_metal(("J10",)):  # tower pads (PWR_A/B, RES_LO) and wire pads: cell potential
        assert _rect_gap(fz, r) >= ST.FIN_TO_CELL_METAL - 1e-6, ref
    for t, (bx, by) in CM.TERMINALS.items():  # tower bolt heads under the board
        head = (bx - BR.TOWER_BOLT_HEAD_D / 2, by - BR.TOWER_BOLT_HEAD_D / 2,
                bx + BR.TOWER_BOLT_HEAD_D / 2, by + BR.TOWER_BOLT_HEAD_D / 2)  # fmt: skip
        assert _rect_gap(fz, head) >= ST.FIN_TO_CELL_METAL, t  # square around the round head: conservative
    assert pytest.approx(9.3) == ST.FIN_H
    assert pytest.approx(ST.FIN_TO_RESISTOR) == ST.Z_PWR - ST.FIN_H - M.PROFILE
    (x0, x1), (y0, y1), (z0, z1) = _bbox("cooling-reservation_VOORLOPIG")
    assert (z0, z1) == (pytest.approx(ST.Z_PWR - ST.FIN_H), pytest.approx(ST.Z_PWR))


def test_fin_reservation_is_clear_of_test_pads():  # HW-014 §7: layout_rc2_power.FIN_KEEPOUT
    for ref, *r in _bottom_metal(("TP",)):
        assert _rect_gap(ST.FIN_ZONE, r) >= ST.FIN_TO_CELL_METAL, ref
