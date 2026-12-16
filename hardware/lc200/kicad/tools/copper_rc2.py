#!/usr/bin/env python3
"""LC200 RC2 power board: current capacity of the 28 A copper, measured on the generated board (HW-015 §3).

The widths are not design intent: they are cut through the *filled* zones in lc200_power.kicad_pcb (after routing and
zone fill), so every signal track or via clearance that narrows a pour is counted. RA-002 M4.

Model (orientation, conservative):
- IPC-2221 chart fit I = k * dT^0.44 * A^0.725 (A in mil^2) per layer: k = 0.048 outer, 0.024 inner. The layers of a
  neck are summed. The fit ignores heat spreading along short necks and into the resistor bodies below, so it
  overestimates the temperature rise of short, wide copper. Real temperature: IR at 28 A (O-35, kwalificatie).
- Via arrays: barrel resistance with the nominal plating; current shares equally.

Usage: python3 hardware/lc200/kicad/tools/copper_rc2.py   (prints the neck table for the committed board)
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_netlist import parse  # noqa: E402

PCB = Path(__file__).resolve().parents[2] / "kicad-rc2" / "power" / "lc200_power.kicad_pcb"

I_CELL = 28.0  # A, REQ (CA-44): maximum continuous DC per LC200
WIRE_SHARE = 0.6  # ASSUME: one resistor (wire pad) carries at most 60 % of I_CELL (two parallel 100 W resistors, tol.)
DT = 20.0  # K, ASSUME (as HW-004): allowed copper rise above the local board temperature
RHO_CU = 1.72e-8  # ohm m, physical constant (20 °C)
PLATING = 20e-6  # m, VERIFY: JLCPCB via barrel plating (nominal, offer)
BOARD_T = 1.6e-3  # m, REQ: board thickness
STACKS = {  # outer, inner finished copper (m); JLCPCB 4-layer options: VERIFY in the offer
    "1oz/0.5oz": (35e-6, 17.5e-6),  # JLCPCB default
    "2oz/1oz": (70e-6, 35e-6),  # HW-004 proposal for the power copper
}
STACK = "2oz/1oz"  # PROPOSED (HW-015 §3); 1oz/0.5oz does not carry 28 A by this model
OUTER = ("F.Cu", "B.Cu")

# neck name -> (net, [(layers, cut ((x0, y0), (x1, y1)))], current A). A cut is a straight line across the path;
# only fill of `net` on its layers that the line crosses counts. Several cuts = parallel paths (capacities add).
IN23 = ("In2.Cu", "B.Cu")
ALL4 = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
NECKS = {
    "PWR_A band (J103 -> column)": ("PWR_A", [(IN23, ((24.0, 0.0), (24.0, 6.6)))], I_CELL * WIRE_SHARE),
    "PWR_A column (-> J101)": ("PWR_A", [(IN23, ((26.0, 16.0), (38.0, 16.0)))], I_CELL),
    "PWR_B pocket -> J102": ("PWR_B", [(IN23, ((26.0, 55.6), (49.4, 55.6))), (("F.Cu",), ((37.0, 54.2), (37.0, 58.7)))],
                             I_CELL),
    "ISO_GND source link (Q101 -> RS101)": ("ISO_GND", [(ALL4, ((19.8, 48.0), (24.6, 48.0)))], I_CELL),
    "SRC_B source link (RS101 -> Q102)": ("SRC_B", [(("F.Cu", "In1.Cu"), ((26.4, 48.5), (37.4, 48.5)))], I_CELL),
    "RES_LO pocket (Q101 -> strip / J107)": ("RES_LO", [(ALL4, ((12.6, 69.0), (24.0, 69.0)))], I_CELL),
    "RES_LO strip (-> J104/J106)": ("RES_LO", [(ALL4, ((11.0, 74.0), (11.0, 82.0)))], I_CELL * WIRE_SHARE),
}  # fmt: skip
VIA_ARRAYS = {"PWR_B": (26.0, 55.1, 38.0, 67.8), "RES_LO": (12.6, 55.1, 24.0, 82.0)}  # pocket rects (F.Cu -> inner)


def ipc2221_current(width_mm: float, thickness: float, dt: float = DT, external: bool = True) -> float:
    k = 0.048 if external else 0.024
    area_mil2 = width_mm / 0.0254 * thickness / 25.4e-6
    return k * dt**0.44 * area_mil2**0.725


def via_resistance(drill: float, plating: float = PLATING, length: float = BOARD_T) -> float:
    return RHO_CU * length / (math.pi * (drill + plating) * plating)


def _node(tree, key):
    return next((x for x in tree if isinstance(x, list) and x and x[0] == key), None)


def filled(tree):
    """{(net, layer): [polygon point lists]} of every filled zone."""
    out = {}
    for z in (x for x in tree if isinstance(x, list) and x and x[0] == "zone"):
        net = _node(z, "net")
        if net is None:
            continue
        name = str(net[1]).split("/")[-1]
        for fp in (x for x in z if isinstance(x, list) and x and x[0] == "filled_polygon"):
            layer = _node(fp, "layer")[1]
            pts = [(float(p[1]), float(p[2])) for p in _node(fp, "pts")[1:]]
            out.setdefault((name, layer), []).append(pts)
    return out


def cut_width(polys, a, b):
    """Length of the segment a-b inside the polygons (even-odd; KiCad fills are fractured, holes slit in)."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    total = 0.0
    for pts in polys:
        ts = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1], strict=False):
            den = (bx - ax) * (y1 - y0) - (by - ay) * (x1 - x0)
            if abs(den) < 1e-12:
                continue
            t = ((x0 - ax) * (y1 - y0) - (y0 - ay) * (x1 - x0)) / den
            u = ((x0 - ax) * (by - ay) - (y0 - ay) * (bx - ax)) / den
            if 0 <= u < 1:
                ts.append(t)
        ts.sort()
        inside = [(max(0.0, s), min(1.0, e)) for s, e in zip(ts[0::2], ts[1::2], strict=False)]
        total += sum(max(0.0, e - s) for s, e in inside) * length
    return total


def necks(tree, stack=STACK):
    """[(name, current, {layer: width}, capacity)]"""
    fills = filled(tree)
    outer, inner = STACKS[stack]
    rows = []
    for name, (net, cuts, i) in NECKS.items():
        widths, cap = {}, 0.0
        for k, (layers, (a, b)) in enumerate(cuts):
            for ly in layers:
                w = cut_width(fills.get((net, ly), []), a, b)
                widths[f"{ly}#{k}" if len(cuts) > 1 else ly] = w
                cap += ipc2221_current(w, outer if ly in OUTER else inner, external=ly in OUTER)
        rows.append((name, i, widths, cap))
    return rows


def pocket_vias(tree, net, rect):
    """Through vias of `net` inside rect: (count, drill) - they carry the F.Cu FET tab current to the inner layers."""
    n, drills = 0, set()
    for v in (x for x in tree if isinstance(x, list) and x and x[0] == "via"):
        x, y = float(_node(v, "at")[1]), float(_node(v, "at")[2])
        if str(_node(v, "net")[1]).split("/")[-1] == net and rect[0] < x < rect[2] and rect[1] < y < rect[3]:
            n += 1
            drills.add(float(_node(v, "drill")[1]))
    return n, min(drills) if drills else 0.0


def main():
    tree = parse(PCB.read_text())
    for stack in STACKS:
        print(f"--- {stack} (dT {DT} K, IPC-2221)")
        for name, i, widths, cap in necks(tree, stack):
            w = ", ".join(f"{ly} {v:.1f}" for ly, v in widths.items())
            print(f"{name:40s} I {i:5.1f} A  cap {cap:5.1f} A  {'OK ' if cap >= i else 'LOW'}  widths mm: {w}")
    for net, rect in VIA_ARRAYS.items():
        n, d = pocket_vias(tree, net, rect)
        r = via_resistance(d * 1e-3) / n if n else float("inf")
        print(f"via array {net}: {n} x {d} mm, {r * 1e6:.0f} uOhm, {I_CELL**2 * r * 1e3:.0f} mW at {I_CELL} A")


if __name__ == "__main__":
    main()
