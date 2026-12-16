"""LC200 rev. A layout claims (HW-002 §6): read from the committed lc200.kicad_pcb, no pcbnew needed.

DRC with schematic parity runs in tools/check_all.sh; these tests pin the design decisions behind the layout.
"""

import csv
import importlib
import math
import sys
from pathlib import Path

import pytest

from thunderstruck.branch_currents import CellPath, ipc2221_width, trace_resistance

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
D = importlib.import_module("lc200_design")
G = importlib.import_module("rev_a_geometry")
parse = importlib.import_module("check_netlist").parse

FAB = KICAD / "fab" / "lc200-rev-a-rc1"
I_CELL_DC_MAX = 28.0  # A, SYNC-001 / CA-44 (V / R_cell_min)


@pytest.fixture(scope="module")
def pcb():
    return parse((KICAD / "lc200.kicad_pcb").read_text())


def _items(tree, kind):
    return [x for x in tree if isinstance(x, list) and x and x[0] == kind]


def _get(node, key):
    return next((x for x in node if isinstance(x, list) and x and x[0] == key), None)


def _short(net):
    return net.split("/")[-1]


def _segments(tree):
    out = []
    for s in _items(tree, "segment"):
        a, b = _get(s, "start"), _get(s, "end")
        out.append(
            (
                _short(_get(s, "net")[1]),
                (float(a[1]), float(a[2])),
                (float(b[1]), float(b[2])),
                float(_get(s, "width")[1]),
                _get(s, "layer")[1],
            )
        )
    return out


def _vias(tree):
    return [(_short(_get(v, "net")[1]), float(_get(v, "at")[1]), float(_get(v, "at")[2])) for v in _items(tree, "via")]


def _footprint(tree, ref):
    for fp in _items(tree, "footprint"):
        for p in fp:
            if isinstance(p, list) and p[:2] == ["property", "Reference"] and p[2] == ref:
                return fp
    raise KeyError(ref)


def _at(fp):
    a = _get(fp, "at")
    return float(a[1]), float(a[2])


# --------------------------------------------------------------------------- stack-up and outline
def test_four_layers_with_in1_as_plane(pcb):
    layers = {x[1]: x[2] for x in _get(pcb, "layers")[1:] if x[1].endswith(".Cu")}
    assert layers == {"F.Cu": "signal", "In1.Cu": "power", "In2.Cu": "signal", "B.Cu": "signal"}


def test_outline_is_the_proposed_rectangle(pcb):
    pts = []
    for s in _items(pcb, "gr_line"):
        if _get(s, "layer")[1] == "Edge.Cuts":
            pts += [(float(_get(s, k)[1]), float(_get(s, k)[2])) for k in ("start", "end")]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    assert (min(xs), max(xs), min(ys), max(ys)) == (0.0, G.W, 0.0, G.L)
    assert G.W >= 41.99  # the board covers the measured resistor pair width


# --------------------------------------------------------------------------- isolation (TS-ISO-02, ADR-0002)
def _in_notch(x):
    return G.PS401_X - 1.9 <= x <= G.PS401_X + 1.9


def test_no_copper_crosses_the_barrier(pcb):
    """SYS nets stay above the 4 mm band, cell nets below it; only PS401/U301 pads sit in or at the band."""
    lo, hi = G.BARRIER_Y - G.BARRIER_GAP / 2, G.BARRIER_Y + G.BARRIER_GAP / 2
    sys_nets = D.SYS_NETS
    for net, a, b, w, _ in _segments(pcb):
        for x, y in (a, b):
            top, bot = (G.BARRIER_Y - 0.3, G.BARRIER_Y + 0.3) if _in_notch(x) else (lo, hi)
            if net in sys_nets:
                assert y + w / 2 <= top + 1e-6, (net, x, y)
            elif not net.startswith("unconnected"):
                assert y - w / 2 >= bot - 1e-6, (net, x, y)
    for net, x, y in _vias(pcb):
        assert not lo - 0.3 < y < hi + 0.3, (net, x, y)
        assert (net in sys_nets) == (y < G.BARRIER_Y), (net, x, y)


def test_only_isolator_and_dcdc_bridge_the_domains(pcb):
    for fp in _items(pcb, "footprint"):
        nets = {_short(_get(p, "net")[1]) for p in _items(fp, "pad") if _get(p, "net")}
        nets = {n for n in nets if not n.startswith("unconnected")}
        ref = next(p[2] for p in fp if isinstance(p, list) and p[:2] == ["property", "Reference"])
        if nets & D.SYS_NETS and nets - D.SYS_NETS:
            assert ref in D.BARRIER_PARTS, ref


def test_barrier_is_a_rule_area_on_all_copper_layers(pcb):
    zones = [z for z in _items(pcb, "zone") if _get(z, "name") and _get(z, "name")[1] == "BARRIER"]
    assert len(zones) == 1
    ka = _get(zones[0], "keepout")
    assert _get(ka, "tracks")[1] == "not_allowed" and _get(ka, "vias")[1] == "not_allowed"
    assert set(_get(zones[0], "layers")[1:]) >= {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"}


def test_mounting_holes_are_at_the_proposed_positions(pcb):
    for i, (x, y) in enumerate(G.HOLES, 1):
        fp = _footprint(pcb, f"H{i}")
        assert _at(fp) == pytest.approx((x, y))
        pad = _items(fp, "pad")[0]
        assert pad[2] == "np_thru_hole" and float(_get(pad, "drill")[1]) == 3.2


# --------------------------------------------------------------------------- current-carrying copper
def test_drain_pours_meet_ipc2221_for_the_worst_case_cell_current():
    """RES_LO and PWR_B: F.Cu + B.Cu pours in parallel (+ In1/In2), each wider than IPC-2221 for 14 A at 20 K."""
    for net in ("RES_LO", "PWR_B"):
        x0, _, x1, _ = G.POWER_RECTS[net]
        assert x1 - x0 >= ipc2221_width(I_CELL_DC_MAX / 2, 20.0, 35e-6) * 1e3, net
    x0, _, x1, _ = G.POWER_RECTS["RES_LO"]
    assert x1 - x0 >= ipc2221_width(I_CELL_DC_MAX, 20.0, 35e-6) * 1e3  # even F.Cu alone


def test_source_neck_between_fet_and_shunt_dissipates_little():
    """Short neck Q101 source leads -> shunt pad on F.Cu only (conservative: ignores B.Cu and vias)."""
    length = (G.YQ - 4.25 - 0.4) - (G.YQ - 11.0 + 3.1)  # source strip edge -> shunt pad edge, mm
    r = trace_resistance(length * 1e-3, 6.2e-3, 35e-6)  # shunt pad width 6.2 mm
    assert length == pytest.approx(3.25)
    assert I_CELL_DC_MAX**2 * r == pytest.approx(0.20, abs=0.01)  # W, F.Cu only (B.Cu + inner layers not counted)
    assert I_CELL_DC_MAX**2 * r < I_CELL_DC_MAX**2 * CellPath().r_shunt  # less than the shunt (0.39 W)


def test_power_pours_are_stitched_on_every_layer(pcb):
    count = {}
    for net, _, _ in _vias(pcb):
        count[net] = count.get(net, 0) + 1
    for net in ("PWR_A", "RES_LO", "PWR_B", "ISO_GND", "SRC_B"):
        assert count.get(net, 0) >= 10, (net, count.get(net))


def test_aux24_daisy_trunk_carries_the_header_rating(pcb):  # O-15: 3 A per pin (BH254V drawing A1)
    trunk = [w for net, a, b, w, layer in _segments(pcb) if net == "AUX24" and layer == "B.Cu" and w >= 1.0]
    assert trunk and min(trunk) >= ipc2221_width(3.0, 10.0, 35e-6) * 1e3


def test_wire_pads_take_2_5_mm2_copper(pcb):  # Vincent 13-12-2026: hole 2.5 mm finished, pad 6 mm
    for ref in ("J103", "J104", "J105", "J106"):
        pad = _items(_footprint(pcb, ref), "pad")[0]
        assert pad[2] == "thru_hole"
        assert float(_get(pad, "drill")[1]) == 2.5
        assert float(_get(pad, "size")[1]) == 6.0
    assert math.pi * (2.5 / 2) ** 2 > 2.5 * 1.5  # hole area leaves room for a 2.5 mm2 conductor and solder


# --------------------------------------------------------------------------- Kelvin and gate (TS-ISO-03)
def test_kelvin_pair_is_symmetric_and_on_top(pcb):
    segs = _segments(pcb)

    def length(net):
        return sum(math.dist(a, b) for n, a, b, _, _ in segs if n == net)

    assert {layer for n, _, _, _, layer in segs if n in ("SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N")} == {"F.Cu"}
    assert length("SHUNT_KP") == pytest.approx(length("SHUNT_KN"), abs=0.05)
    assert length("INA_P") == pytest.approx(length("INA_N"), abs=0.05)
    assert length("SHUNT_KP") < 8.0


def test_driver_and_analog_returns_tie_at_the_q101_source(pcb):  # ADR-0002 star point
    for ref in ("NT104", "NT201"):
        x, y = _at(_footprint(pcb, ref))
        x0, y0, x1, y1 = G.POWER_RECTS["ISO_GND"]
        assert x0 <= x <= x1 and abs(y - y0) < 1.0, ref


# --------------------------------------------------------------------------- thermal reservations
def test_ca33_bottom_mask_windows_under_the_fets(pcb):
    rects = [r for r in _items(pcb, "gr_rect") if _get(r, "layer")[1] == "B.Mask"]
    assert len(rects) == 2
    for q in ("Q101", "Q102"):
        qx, qy = _at(_footprint(pcb, q))
        assert any(
            float(_get(r, "start")[1]) < qx < float(_get(r, "end")[1])
            and float(_get(r, "start")[2]) < qy < float(_get(r, "end")[2])
            for r in rects
        ), q


def test_ntc_pads_on_the_bottom_over_each_resistor_profile(pcb):
    for ref, cx in (("J201", G.RES_CENTRES_X[0]), ("J202", G.RES_CENTRES_X[1])):
        fp = _footprint(pcb, ref)
        assert _get(fp, "layer")[1] == "B.Cu"
        x, y = _at(fp)
        assert abs(x - cx) < 7.5  # inside the 15 mm profile
        assert G.PAIR_Y_BODY_TOP < y < G.PAIR_Y_BODY_TOP + 60.0


# --------------------------------------------------------------------------- order package
def test_jlcpcb_bom_and_cpl_list_the_same_parts():
    with open(FAB / "lc200-rev-a-rc1_bom_jlcpcb.csv") as f:
        bom = {r for row in csv.DictReader(f) for r in row["Designator"].split(",")}
    with open(FAB / "lc200-rev-a-rc1_cpl_jlcpcb.csv") as f:
        cpl = {row["Designator"]: row for row in csv.DictReader(f)}
    assert bom == set(cpl)
    assert all(row["Layer"] == "Top" for row in cpl.values())  # single-sided SMT assembly
    hand = {p.ref for p in D.PARTS if p.extra.get("assembly") == "hand" or p.dnp}
    assert not bom & hand
    for row in cpl.values():
        assert 0 < float(row["Mid X"].removesuffix("mm")) < G.W and 0 < float(row["Mid Y"].removesuffix("mm")) < G.L


def test_continuous_worst_case_fet_loss_is_not_yet_shown_thermally():  # O-35, HW-007 §4
    """28 A DC at 2 mOhm (O-35 assumption, hot) against the datasheet R_thJA (IPT012N08N5 rev 2.1: 40 K/W max,
    6 cm2 single 70 um layer, vertical board, still air). Only an orientation: the real board differs (4 layers,
    stitching, gap pad). Continuous 28 A needs the prototype IR measurement before it is claimed."""
    p_fet = I_CELL_DC_MAX**2 * 2e-3
    assert p_fet == pytest.approx(1.57, abs=0.01)
    assert p_fet * 40.0 == pytest.approx(62.7, abs=0.2)  # K rise at the datasheet reference board


# --------------------------------------------------------------------------- cost (HW-007 §9, offline snapshot)
def test_cost_per_board_from_the_price_snapshot():
    c = importlib.import_module("bom_cost")
    parts = c.load()
    assert {p["LCSC"] for p in parts} == {r["LCSC"] for r in c.jlc_rows()}  # snapshot covers the JLCPCB BOM
    assert c.extended_count(parts) == 20
    assert [round(c.parts_per_board(parts, n), 2) for n in (2, 10, 20)] == [15.01, 12.91, 12.35]
    assert [tuple(round(x) for x in c.order_estimate(parts, n)) for n in (2, 10, 20)] == [(71, 94), (26, 31), (20, 23)]
    assert all(p["Stock"] >= 20 * p["QtyPerBoard"] for p in parts)  # 20 boards in stock on the snapshot date


@pytest.mark.xfail(
    strict=True, reason="RA-001 R1: H1/H2 sit in the barrier band; a metal M3 screw bridges SYS and cell"
)
def test_no_mounting_hole_in_the_barrier_band():
    lo, hi = G.BARRIER_Y - G.BARRIER_GAP / 2, G.BARRIER_Y + G.BARRIER_GAP / 2
    washer_r = 3.5  # M3 washer / pan head reach (PROPOSED keep-out radius)
    assert all(y + washer_r < lo or y - washer_r > hi for _, y in G.HOLES)
