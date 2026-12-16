"""LC200 RC2 controller board layout claims (HW-010 §1, §2, §11): read from the committed lc200_ctrl.kicad_pcb.

DRC with schematic parity runs in tools/check_all.sh; these tests pin the mechanical and isolation decisions.
"""

import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "hardware" / "lc200"
sys.path.insert(0, str(ROOT / "kicad" / "tools"))
parse = importlib.import_module("check_netlist").parse
D = importlib.import_module("lc200_design")
SYS_NETS = importlib.import_module("lc200_rc2").boards()[1].SYS_NETS
BR = importlib.import_module("bracket_rc2")
CM = importlib.import_module("config_modes")
PCB = ROOT / "kicad-rc2" / "controller" / "lc200_ctrl.kicad_pcb"
BARRIER_Y = 37.0  # PROPOSED, layout_rc2_ctrl.py (41 at 87.5 mm; -2.5 with the body, -1.5 for room on the cell side)
BARRIER_GAP = 4.0  # REQ CA-IS374x SOIC16-NB creepage
W = 50.0  # user 13-12: wider board, same as the power board
PX = (W - BR.M.PAIR_W) / 2


@pytest.fixture(scope="module")
def pcb():
    return parse(PCB.read_text())


def _items(tree, kind):
    return [x for x in tree if isinstance(x, list) and x and x[0] == kind]


def _get(node, key):
    return next((x for x in node if isinstance(x, list) and x and x[0] == key), None)


def _ref(fp):
    return next(x[2] for x in fp if isinstance(x, list) and x[:2] == ["property", "Reference"])


def _footprints(tree):
    return {_ref(f): f for f in _items(tree, "footprint")}


def test_same_outline_as_the_power_board(pcb):  # Vincent 13-12: everything the same size
    xs, ys = [], []
    for s in _items(pcb, "gr_line"):
        if _get(s, "layer")[1] == "Edge.Cuts":
            for k in ("start", "end"):
                xs.append(float(_get(s, k)[1]))
                ys.append(float(_get(s, k)[2]))
    width, length = max(xs) - min(xs), max(ys) - min(ys)
    assert (width, length) == (W, pytest.approx(BR.power_board_length()))


def test_standoff_holes_sit_on_the_bracket_inserts(pcb):  # stacked on the same four columns
    y0 = (BR.power_board_length() - BR.M.BODY_L) / 2  # board y of the resistor body end
    expected = sorted((PX + x, y0 + y) for x in BR.INSERT_X for y in (BR.INSERT_Y, BR.M.BODY_L - BR.INSERT_Y))
    fps = _footprints(pcb)
    holes = sorted((float(_get(f, "at")[1]), float(_get(f, "at")[2])) for r, f in fps.items() if r.startswith("H"))
    assert [h for xy in holes for h in xy] == pytest.approx([e for xy in expected for e in xy])
    assert expected[0] == (8.0, 10.25)  # pair x 4 + 4 mm overhang; body end at 11.25 on 82.5 mm


def test_connectors_sides_and_positions(pcb):
    fps = _footprints(pcb)
    for half, (x, y) in CM.B2B.items():  # HW-012: bottom-entry sockets on top, over the J701x hole pattern
        f = fps["J702" + half]
        assert _get(f, "layer")[1] == "F.Cu"
        assert (float(_get(f, "at")[1]), float(_get(f, "at")[2])) == (pytest.approx(x), pytest.approx(y))
    assert _get(fps["J303"], "layer")[1] == "F.Cu"
    assert float(_get(fps["J303"], "at")[2]) < 15  # SATA at the short edge, SYS end


def _ps401_notch(pcb):
    """PS401 pins 2/3 sit in the band; the module's own pin pitch rules there. Pin column x +- 1.9, from the board."""
    f = _footprints(pcb)["PS401"]
    x = float(_get(f, "at")[1]) + float(_get(_items(f, "pad")[0], "at")[1])  # SIP4: one pin column (rotation 0/180)
    return (x - 1.9, x + 1.9)


def _band_part_in_notch(pts, lo, hi, notch, n=50):
    """The part of a segment inside the barrier band must lie in the PS401 notch."""
    (x0, y0), (x1, y1) = pts
    for i in range(n + 1):
        t = i / n
        x, y = x0 + t * (x1 - x0), y0 + t * (y1 - y0)
        if lo < y < hi and not notch[0] < x < notch[1]:
            return False
    return True


ROUTED = not (PCB.parent / "PLACEMENT_ONLY").exists()


@pytest.mark.skipif(not ROUTED, reason="placement only (HW-013 §9): routing and pours follow")
def test_no_copper_crosses_the_barrier(pcb):  # TS-ISO-02: only U301 and PS401 bridge SYS and cell
    lo, hi = BARRIER_Y - BARRIER_GAP / 2, BARRIER_Y + BARRIER_GAP / 2
    notch = _ps401_notch(pcb)
    assert notch[0] < 17.35 < notch[1]  # HW-013 §9: PS401 pin column at x 17.35
    bad = []
    for s in _items(pcb, "segment"):
        net = _get(s, "net")[1].split("/")[-1]
        pts = [(float(_get(s, k)[1]), float(_get(s, k)[2])) for k in ("start", "end")]
        ys = [y for _, y in pts]
        wrong_side = max(ys) >= BARRIER_Y if net in SYS_NETS else min(ys) <= BARRIER_Y
        if wrong_side or not _band_part_in_notch(pts, lo, hi, notch):
            bad.append((net, pts))
    for v in _items(pcb, "via"):
        net, y = _get(v, "net")[1].split("/")[-1], float(_get(v, "at")[2])
        if (net in SYS_NETS and y > lo) or (net not in SYS_NETS and y < hi):
            bad.append((net, y))
    assert not bad
    names = [_get(z, "net") for z in _items(pcb, "zone")]
    zones = {n[1].split("/")[-1] for n in names if n and n[1]}
    assert {"SYS_GND", "ISO_DGND"} <= zones


def test_rework_items_are_reachable_from_the_top(pcb):  # Vincent 13-12: test pads, rework parts, reserve I/O
    fps = _footprints(pcb)
    holes = [(float(_get(f, "at")[1]), float(_get(f, "at")[2])) for r, f in fps.items() if r.startswith("H")]
    lo, hi = BARRIER_Y - BARRIER_GAP / 2, BARRIER_Y + BARRIER_GAP / 2
    rework = [r for r in fps if r.startswith("TP")] + ["R408", "U403", "J601", "J603", "TH601", "C304", "R307"]
    assert len([r for r in rework if r.startswith("TP")]) == 13
    for ref in rework:
        f = fps[ref]
        x, y = float(_get(f, "at")[1]), float(_get(f, "at")[2])
        assert _get(f, "layer")[1] == "F.Cu", ref  # top side: reachable with the board in the stack
        assert not lo - 1.0 < y < hi + 1.0, ref  # never in or at the barrier (HW-008 rule 3)
        assert all((x - hx) ** 2 + (y - hy) ** 2 > 4.0**2 for hx, hy in holes), ref  # clear of the standoffs


def test_tower_cutouts_and_keepouts(pcb):  # HW-013 §8/§9: collar holes A/B, edge notch L, conductor keep-outs
    holes = {}
    for c in _items(pcb, "gr_circle"):
        if _get(c, "layer")[1] == "Edge.Cuts":
            cx, cy = float(_get(c, "center")[1]), float(_get(c, "center")[2])
            holes[(cx, cy)] = float(_get(c, "end")[1]) - cx
    for t in ("A", "B"):
        assert holes[CM.TERMINALS[t]] == pytest.approx(6.5)  # collar hole d 13 (collar 12 + 0.5 per side)
    names = {_get(z, "name")[1] for z in _items(pcb, "zone") if _get(z, "name")}
    assert {"TOWER_A", "TOWER_B", "TOWER_L"} <= names
    assert any(_get(a, "layer")[1] == "Edge.Cuts" for a in _items(pcb, "gr_arc"))  # notch for L
    assert CM.sys_side_terminals() == {"A"}  # only A needs the 4 mm SYS keep-out (option (a))
