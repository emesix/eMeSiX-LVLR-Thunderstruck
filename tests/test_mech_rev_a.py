"""LC200 rev. A mechanical fit models (V-1): derived pair dimensions, STL geometry vs layout and drill files."""

import importlib
import io
import sys
import zipfile
from pathlib import Path

import pytest

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
M = importlib.import_module("mech_rev_a")
G = importlib.import_module("rev_a_geometry")
MECH = KICAD.parent / "mech" / "lc200-rev-a-rc1"
FAB = KICAD / "fab" / "lc200-rev-a-rc1" / "lc200-rev-a-rc1_gerber.zip"


@pytest.fixture(scope="module")
def board():
    return M.Board((KICAD / "lc200.kicad_pcb").read_text())


# --------------------------------------------------------------------------- pair: measured -> derived (HW-007 §2.1)
def test_derived_lip_hole_pattern_follows_from_the_measurements():
    pitch_long, edge, pitch_trans, end = (
        M.HOLE_PITCH_LONG,
        M.HOLE_FROM_LIP_EDGE,
        M.HOLE_PITCH_TRANS,
        M.HOLE_FROM_BODY_END,
    )
    assert pitch_long == pytest.approx(44.2)  # 40.7 inner edges + 2 x 1.75
    assert edge == pytest.approx(3.15)  # 1.4 edge-to-edge + 1.75
    assert pitch_trans == pytest.approx(35.7)  # 42 - 2 x 3.15
    assert end == pytest.approx(7.9)  # (60 - 44.2) / 2, symmetry ASSUME
    width = 2 * (M.LIP_W + M.PROFILE)
    assert width == pytest.approx(M.PAIR_W)  # 2 x (6 + 15) = 42 vs 41.99 measured
    stub = M.WIRE_STUB
    assert stub == pytest.approx(12.5)


def test_layout_pair_drawing_uses_the_same_hole_pattern(board):
    circles = sorted(
        board.s(*M._xy(M._get(g, "center"))) for g in board.user1 if g[0] == "gr_circle"
    )  # proposed position on User.1
    xs = sorted({c[0] for c in circles})
    ys = sorted({c[1] for c in circles})
    assert xs[1] - xs[0] == pytest.approx(M.HOLE_PITCH_TRANS)
    assert ys[1] - ys[0] == pytest.approx(M.HOLE_PITCH_LONG)
    assert xs[0] == pytest.approx(G.PAIR_X0 + M.HOLE_FROM_LIP_EDGE)


# --------------------------------------------------------------------------- dummy vs layout vs drill files
def _excellon(name):
    with zipfile.ZipFile(FAB) as z:
        text = io.TextIOWrapper(z.open(name)).read()
    tools, out, d = {}, [], None
    for ln in text.splitlines():
        if ln.startswith("T") and "C" in ln:
            tools[ln.split("C")[0]] = float(ln.split("C")[1])
        elif ln.startswith("T"):
            d = tools.get(ln.strip())
        elif ln.startswith("X") and d is not None:
            x, y = ln[1:].split("Y")
            out.append((round(float(x), 2), round(float(y), 2), d))
    return out


def test_dummy_holes_equal_the_fab_drill_files(board):
    """Hole list of the STL generator (from footprints) against KiCad's own Excellon output (vias left out)."""
    drill = [h for h in _excellon("lc200-PTH.drl") + _excellon("lc200-NPTH.drl") if h[2] >= 0.65]
    mine = [(round(x, 2), round(y, 2), d) for x, y, d in board.holes()]
    assert sorted(mine) == sorted(drill)
    assert sum(1 for h in mine if h[2] == 3.2) == 4  # M3 mounting holes
    assert sum(1 for h in mine if h[2] == 6.4) == 2  # J101/J102
    assert sum(1 for h in mine if h[2] == 2.5) == 4  # J103-J106


def test_committed_scad_matches_the_generator(board):
    for name, text in M.scad_sources(board).items():
        assert (MECH / name).read_text() == text, name


def test_stl_outlines_are_one_to_one():
    def flat(name):
        return [v for axis in M.bbox(M.read_stl(MECH / f"lc200-rev-a-rc1_{name}.stl")) for v in axis]

    assert flat("pcb-dummy") == pytest.approx([0, G.W, 0, G.L, 0, 1.6], abs=1e-3)
    assert flat("pair-template") == pytest.approx([0, M.PAIR_W, 0, M.TOTAL_L, 0, M.TEMPLATE_T], abs=1e-3)
    env = M.bbox(M.read_stl(MECH / "lc200-rev-a-rc1_envelope.stl"))
    assert env[0] == pytest.approx((0, G.W), abs=1e-3) and env[1] == pytest.approx((0, G.L), abs=1e-3)
    assert env[2][0] == pytest.approx(-max(d for _, _, d in M.KEEPOUT.values()))


def test_underside_protrusions_exceed_the_assumed_gap():
    """1-2 mm free space under the PCB (ASSUME, Vincent) is less than what THT parts and wires need: the clamp
    housing needs openings there (V-6). IDC pins 1.4 mm come from the KiCad model."""
    gap_max = 2.0
    assert min(d for _, _, d in M.KEEPOUT.values()) > gap_max
    tht, ntc = M.THT_PROTRUSION, M.NTC_COLUMN[1]
    assert tht > gap_max and ntc > gap_max


@pytest.mark.xfail(strict=True, reason="V-1 finding 13-12: J103/J105 sit above the resistor body (HW-007 §8)")
def test_resistor_wire_pads_are_reachable_beside_the_body(board):
    """A pad must lie outside the body footprint: under the PCB there is only the 1-2 mm gap above the profile."""
    x0, x1 = G.PAIR_X0, G.PAIR_X0 + M.PAIR_W
    y0, y1 = G.PAIR_Y_BODY_TOP, G.PAIR_Y_BODY_TOP + M.BODY_L
    for ref in ("J103", "J104", "J105", "J106"):
        x, y, _ = board.place(ref)
        r = 3.0  # pad radius
        inside = x0 - r < x < x1 + r and y0 - r < y < y1 + r
        assert not inside, ref
