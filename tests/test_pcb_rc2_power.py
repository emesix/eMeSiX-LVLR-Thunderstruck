"""LC200 RC2 power board layout claims (HW-010 §11, HW-011, RA-001 R1): read from the committed lc200_power.kicad_pcb.

DRC with schematic parity runs in tools/check_all.sh; these tests pin the mechanical and isolation decisions.
"""

import importlib
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "hardware" / "lc200"
sys.path.insert(0, str(ROOT / "kicad" / "tools"))
parse = importlib.import_module("check_netlist").parse
BR = importlib.import_module("bracket_rc2")
S = importlib.import_module("stack_study")
PCB = ROOT / "kicad-rc2" / "power" / "lc200_power.kicad_pcb"
L = BR.power_board_length()
Y0 = (L - BR.M.BODY_L) / 2  # board y of the resistor body end (11.25)
PLATFORMS = ((Y0 - 6.0, Y0 + 4.0), (L - Y0 - 4.0, L - Y0 + 6.0))  # frame platforms under the board
RING_R = 4.0
W = 50.0  # user 13-12: wider board, centred over the 42 mm pair
PX = (W - BR.M.PAIR_W) / 2  # RA-001 R1: copper-free 8 mm on all layers


@pytest.fixture(scope="module")
def pcb():
    if not PCB.exists():
        pytest.skip("power board layout not generated yet")
    return parse(PCB.read_text())


def _items(tree, kind):
    return [x for x in tree if isinstance(x, list) and x and x[0] == kind]


def _get(node, key):
    return next((x for x in node if isinstance(x, list) and x and x[0] == key), None)


def _ref(fp):
    return next(x[2] for x in fp if isinstance(x, list) and x[:2] == ["property", "Reference"])


def _fps(tree):
    return {_ref(f): f for f in _items(tree, "footprint")}


def _xy(fp):
    a = _get(fp, "at")
    return float(a[1]), float(a[2])


def _side(fp):
    return _get(fp, "layer")[1]


def _pads(fp):
    """Absolute pad centres (rotation of the footprint applied)."""
    x0, y0 = _xy(fp)
    a = _get(fp, "at")
    rot = math.radians(float(a[3])) if len(a) > 3 else 0.0
    out = []
    for p in _items(fp, "pad"):
        px, py = float(_get(p, "at")[1]), float(_get(p, "at")[2])
        out.append((x0 + px * math.cos(rot) + py * math.sin(rot), y0 - px * math.sin(rot) + py * math.cos(rot)))
    return out


def test_outline_is_the_bracket_platform(pcb):
    xs, ys = [], []
    for s in _items(pcb, "gr_line"):
        if _get(s, "layer")[1] == "Edge.Cuts":
            for k in ("start", "end"):
                xs.append(float(_get(s, k)[1]))
                ys.append(float(_get(s, k)[2]))
    assert (max(xs) - min(xs), max(ys) - min(ys)) == (W, pytest.approx(L))


def test_wire_pads_sit_just_inside_the_lead_holes(pcb):  # HW-010 §11, user 13-12: wires bent in 2.5 mm
    fps = _fps(pcb)
    pad = BR.wire_pad_from_body()
    assert BR.M.LUG_HOLE_FROM_BODY_END - pad == pytest.approx(2.5)
    expected = {
        "J103": (PX + 13.5, Y0 - pad),
        "J105": (PX + 28.5, Y0 - pad),
        "J104": (PX + 13.5 - 1.75, L - Y0 + pad),  # HW-013 §9: 1.75 mm out, tower L between them
        "J106": (PX + 28.5 + 1.75, L - Y0 + pad),
    }
    for ref, (x, y) in expected.items():
        assert _xy(fps[ref]) == (pytest.approx(x), pytest.approx(y)), ref
    assert expected["J103"][1] == pytest.approx(4.0)  # pad edge 1 mm from the board end


def test_holes_and_r1_rings(pcb):  # standoffs on the inserts, access holes over the lip screws, 8 mm copper-free
    fps = _fps(pcb)
    standoffs = sorted(_xy(f) for r, f in fps.items() if r in ("H1", "H2", "H3", "H4"))
    access = sorted(_xy(f) for r, f in fps.items() if r in ("H11", "H12", "H13", "H14"))
    assert standoffs == sorted((PX + x, Y0 + y) for x in BR.INSERT_X for y in (BR.INSERT_Y, BR.M.BODY_L - BR.INSERT_Y))
    flat = [v for xy in sorted((PX + x, Y0 + y) for x, y in BR.lip_holes()) for v in xy]
    assert [v for xy in access for v in xy] == pytest.approx(flat)
    rings = [z for z in _items(pcb, "zone") if _get(z, "name") and _get(z, "name")[1] == "R1_RING"]
    assert len(rings) == 8
    for z in rings:
        layers = _get(z, "layers")[1:]
        assert {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"} <= set(layers) or layers == ["*.Cu"]
        k = _get(z, "keepout")
        assert all(_get(k, w)[1] == "not_allowed" for w in ("tracks", "vias", "copperpour"))
        pts = [(float(p[1]), float(p[2])) for p in _get(_get(z, "polygon"), "pts")[1:]]
        cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
        assert min(math.hypot(x - cx, y - cy) for x, y in pts) == pytest.approx(RING_R, abs=0.01)


def test_nothing_hits_the_frame_platforms(pcb):  # no bottom parts, pin tails or bolt nuts on the platforms
    fps = _fps(pcb)
    for ref, f in fps.items():
        if ref.startswith("H") or ref in ("J103", "J104", "J105", "J106"):  # holes; wire pads go through the slots
            continue
        if ref == "J107":  # tower L: its bolt head sits in the platform pocket (bracket_rc2.TOWER_POCKET)
            continue
        tht = any(_get(p, "drill") for p in _items(f, "pad"))
        if _side(f) == "B.Cu" or tht:
            for _, y in _pads(f):
                assert not any(lo - 0.5 < y < hi + 0.5 for lo, hi in PLATFORMS), ref
    for ref in ("J101", "J102"):  # towers A/B: M6 bolt head + washer (r 8) below the board, in the 12.3 mm gap
        _, y = _xy(fps[ref])
        assert PLATFORMS[0][1] <= y - 8.0 and y + 8.0 <= PLATFORMS[1][0], ref


def test_test_pads_on_the_bench_side(pcb):  # HW-011 §2: 26 test pads, bottom, body zone
    fps = _fps(pcb)
    tps = {r: f for r, f in fps.items() if r.startswith("TP")}
    assert len(tps) == 26
    for ref, f in tps.items():
        assert _side(f) == "B.Cu", ref
        _, y = _xy(f)
        assert PLATFORMS[0][1] < y < PLATFORMS[1][0], ref


def test_power_stage_order(pcb):  # sources up into ISO_GND/SRC_B, drains down into RES_LO / PWR_B
    fps = _fps(pcb)
    for q in ("Q101", "Q102"):
        _, yq = _xy(fps[q])
        _, yrs = _xy(fps["RS101"])
        _, yd = _xy(fps["D101"])
        assert yrs < yq < yd
    assert _xy(fps["Q101"])[0] < _xy(fps["D101"])[0] < _xy(fps["Q102"])[0]


def test_tower_l_bolt_head_fits_the_platform_pocket(pcb):  # HW-013 §9
    x, y = _xy(_fps(pcb)["J107"])
    px, py, r, depth = BR.tower_pocket()
    assert (px + PX, py + Y0) == (pytest.approx(x), pytest.approx(y))
    assert r >= BR.TOWER_BOLT_HEAD_D / 2 + 0.5 and depth >= BR.TOWER_BOLT_HEAD_H + 0.5
    assert BR.TOP_T - depth >= 1.5  # floor left under the pocket


def test_ca33_mask_windows_under_the_fets_inside_the_fin_zone(pcb):  # CA-33, HW-014 §4/§7
    rects = [r for r in _items(pcb, "gr_rect") if _get(r, "layer")[1] == "B.Mask"]
    assert len(rects) == 2
    x0, y0, x1, y1 = S.FIN_ZONE
    fets = {q: _xy(_fps(pcb)[q]) for q in ("Q101", "Q102")}
    for q, (qx, qy) in fets.items():
        hit = [r for r in rects
               if float(_get(r, "start")[1]) < qx < float(_get(r, "end")[1])
               and float(_get(r, "start")[2]) < qy < float(_get(r, "end")[2])]  # fmt: skip
        assert len(hit) == 1, q
        (_, sx, sy), (_, ex, ey) = _get(hit[0], "start"), _get(hit[0], "end")
        assert x0 < float(sx) and float(ex) < x1 and y0 < float(sy) and float(ey) < y1, q


def _zone_rects(pcb):
    out = []
    for z in _items(pcb, "zone"):
        if _get(z, "keepout") is not None or _get(z, "net") is None:
            continue
        name = _get(z, "name")
        pts = [(float(x[1]), float(x[2])) for x in _get(_get(z, "polygon"), "pts")[1:]]
        xs, ys = [x for x, _ in pts], [y for _, y in pts]
        out.append((str(_get(z, "net")[1]), name[1] if name else "", (min(xs), min(ys), max(xs), max(ys))))
    return out


def test_same_net_power_zones_overlap(pcb):  # 16-12: touching zones do not join; the 28 A path must be continuous
    power = ("RES_LO", "PWR_B", "ISO_GND", "SRC_B", "PWR_A")
    for net in power:
        rects = [r for n, name, r in _zone_rects(pcb) if n.split("/")[-1] == net and name]
        assert rects, net
        joined, todo = [rects[0]], rects[1:]
        while todo:
            nxt = [r for r in todo
                   if any(min(r[2], j[2]) - max(r[0], j[0]) >= 1.0 and min(r[3], j[3]) - max(r[1], j[1]) >= 1.0
                          for j in joined)]  # fmt: skip
            assert nxt, (net, todo)
            joined += nxt
            todo = [r for r in todo if r not in nxt]


def test_stack_test_pads_are_reachable_from_the_long_sides(pcb):  # RA-002 M7, HW-015 §4
    fps = _fps(pcb)
    for ref in ("TP101", "TP106", "TP201", "TP405", "TP501", "TP510"):
        x, y = _xy(fps[ref])
        assert _side(fps[ref]) == "B.Cu", ref
        assert min(x, 50.0 - x) <= 3.0, (ref, x)
        assert Y0 + 4.75 <= y <= L - Y0 - 4.75, (ref, y)  # beside the body, clear of the frame platforms


def _pad_xy(fp, num):
    x0, y0 = _xy(fp)
    a = _get(fp, "at")
    rot = math.radians(float(a[3])) if len(a) > 3 else 0.0
    p = next(p for p in _items(fp, "pad") if p[1] == num)
    px, py = float(_get(p, "at")[1]), float(_get(p, "at")[2])
    return x0 + px * math.cos(rot) + py * math.sin(rot), y0 - px * math.sin(rot) + py * math.cos(rot)


def _segments(tree, net):
    out = []
    for s in _items(tree, "segment"):
        if str(_get(s, "net")[1]).split("/")[-1] == net:
            a, b = _get(s, "start"), _get(s, "end")
            out.append(((float(a[1]), float(a[2])), (float(b[1]), float(b[2])), _get(s, "locked") is not None))
    return out


def test_gate_driver_next_to_the_q101_gate(pcb):  # HW-015 §2: gate loop first (16-12 placement order)
    fps = _fps(pcb)
    gx, gy = _pad_xy(fps["Q101"], "1")
    ux, uy = _xy(fps["U101"])
    assert math.hypot(ux - gx, uy - gy) <= 8.0, ((ux, uy), (gx, gy))  # 16-12: 7.2 (R18: 6.4)


def test_kelvin_pair_is_prerouted_to_the_filter(pcb):  # HW-015 §2: SHUNT_KP/KN locked from RS101 to R201/R202
    fps = _fps(pcb)
    for net, ref in (("SHUNT_KP", "R201"), ("SHUNT_KN", "R202")):
        segs = [s for s in _segments(pcb, net) if s[2]]
        ends = {(round(x, 3), round(y, 3)) for a, b, _ in segs for x, y in (a, b)}
        tx, ty = _pad_xy(fps[ref], "1")
        assert (round(tx, 3), round(ty, 3)) in ends, (net, (tx, ty))


def test_th201_near_q101_over_the_agnd_plane(pcb):  # lc200_design "NTC bij de FET's"; HW-015 §6 deviation
    fps = _fps(pcb)
    x, y = _xy(fps["TH201"])
    gx, gy = _pad_xy(fps["Q101"], "1")
    assert math.hypot(x - gx, y - gy) <= 16.0, (x, y)
    on_in1 = ("RES_LO_POCKET", "RES_LO_L", "RES_LO_STRIP", "PWR_B_POCKET", "ISO_GND", "ISO_GND_RS", "SRC_B")
    in1_power = [r for _, name, r in _zone_rects(pcb) if name in on_in1]  # everywhere else In1 is ISO_AGND
    assert len(in1_power) == len(on_in1)
    for px, py in _pads(fps["TH201"]):
        assert not any(r[0] <= px <= r[2] and r[1] <= py <= r[3] for r in in1_power), (px, py)


def test_ntc_filters_at_the_stack_connector(pcb):  # 16-12: the RC sits at the ADC pin (J701B), not across the board
    fps = _fps(pcb)
    pins = _pads(fps["J701B"])
    for ref in ("R231", "R233", "R235", "C230", "C231", "C232"):
        x, y = _xy(fps[ref])
        assert min(math.hypot(x - px, y - py) for px, py in pins) <= 15.0, (ref, x, y)  # 16-12: 11..14 (was up to 36)


def test_no_test_pad_in_a_power_pocket(pcb):  # 16-12: TP401 in ISO_GND_RS was boxed in by the track keep-out
    fps = _fps(pcb)
    names = ("RES_LO_POCKET", "RES_LO_L", "RES_LO_STRIP", "PWR_B_POCKET", "ISO_GND", "ISO_GND_RS")
    pockets = [r for _, name, r in _zone_rects(pcb) if name in names]
    assert len(pockets) == 6
    for ref, fp in fps.items():
        if ref.startswith("TP"):
            x, y = _xy(fp)
            assert not any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in pockets), (ref, x, y)
