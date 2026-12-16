#!/usr/bin/env python3
"""1:1 mechanical fit models for LC200 rev. A (V-1 fit check), generated from the committed layout.

    python3 hardware/lc200/kicad/tools/mech_rev_a.py      # needs openscad and kicad-cli

Writes hardware/lc200/mech/lc200-rev-a-rc1/:
  pcb-dummy       board outline, real thickness, every footprint drill hole, engraved labels + resistor pair outline
  envelope        KiCad 3D models (board + parts) plus keep-out volumes for bolts, wire pads, NTCs, gap pads
  pair-template   resistor pair footprint 42 x 85 mm with the four lip holes (derived, PROVISIONAL)

Frame of all STL files: mm, x to the right, y up from the lower-left board corner (= KiCad drill/aux origin,
y_stl = L - y_kicad), z up from the board underside. No clamp housing is modelled (Vincent, 13-12-2026).
"""

import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rev_a_geometry as G  # noqa: E402
from check_netlist import parse  # noqa: E402

KICAD = Path(__file__).resolve().parents[1]
PCB = KICAD / "lc200.kicad_pcb"
OUT = KICAD.parent / "mech" / "lc200-rev-a-rc1"

# ---------------------------------------------------------------- resistor pair (Vincent, 13-12-2026)
PAIR_W = 42.0  # MEASURED 41.99, nominal 42
BODY_L = 60.0  # MEASURED
TOTAL_L = 85.0  # MEASURED incl. wires
PROFILE = 15.0  # MEASURED 15 x 15
LIP_W = 6.0  # MEASURED
LIP_HOLE_D = 3.5  # MEASURED
LIP_HOLE_INNER_EDGES = 40.7  # MEASURED, along the lip
LIP_EDGE_TO_HOLE_EDGE = 1.4  # MEASURED
HOLE_PITCH_LONG = LIP_HOLE_INNER_EDGES + LIP_HOLE_D  # DERIVED 44.2
HOLE_FROM_LIP_EDGE = LIP_EDGE_TO_HOLE_EDGE + LIP_HOLE_D / 2  # DERIVED 3.15
HOLE_PITCH_TRANS = PAIR_W - 2 * HOLE_FROM_LIP_EDGE  # DERIVED 35.7
HOLE_FROM_BODY_END = (BODY_L - HOLE_PITCH_LONG) / 2  # DERIVED 7.9, ASSUME symmetric along the body
WIRE_STUB = (TOTAL_L - BODY_L) / 2  # ASSUME one wire per body end, equal length: 12.5
# resistor lead (Vincent 13-12): round 2 mm, ~12.5 mm long, last 5.5 mm flattened to 0.85 x 3.75, flat face
# VERTICAL, hole 1.8 in the middle of the flat part
LUG_D = 2.0  # MEASURED
LUG_FLAT_L = 5.5  # MEASURED
LUG_FLAT_T = 0.85  # MEASURED
LUG_FLAT_W = 3.75  # MEASURED, vertical
LUG_HOLE_D = 1.8  # MEASURED
LUG_HOLE_FROM_BODY_END = WIRE_STUB - LUG_FLAT_L / 2  # DERIVED 9.75
PROFILE_CENTRES = (LIP_W + PROFILE / 2, PAIR_W - LIP_W - PROFILE / 2)  # DERIVED 13.5, 28.5 (wire exit ASSUME)
TEMPLATE_T = 2.0  # PROPOSED template thickness

# ---------------------------------------------------------------- keep-out volumes (PROPOSED reservations, no parts)
KEEPOUT = {  # ref prefix -> (diameter, height above board top, depth below board underside)
    "J101": (13.0, 8.0, 6.0),  # M6 bolt head / cable lug above, nut below
    "J102": (13.0, 8.0, 6.0),
    "J103": (7.0, 3.0, 4.0),  # 2.5 mm2 wire, solder fillet both sides, insulation below
    "J104": (7.0, 3.0, 4.0),
    "J105": (7.0, 3.0, 4.0),
    "J106": (7.0, 3.0, 4.0),
}
NTC_COLUMN = (6.0, 6.0)  # diameter, depth below the board: leaded NTC to the resistor through the housing opening
NO_MODEL_BODY = {  # parts without a KiCad 3D model: body height above the board is ASSUME (no datasheet value)
    "PS401": 12.0,
    "RS101": 3.0,
}
THT_PROTRUSION = 3.0  # ASSUME untrimmed lead length below the board for parts without a model (PS401)
ENGRAVE = 0.4  # mm deep, top face
Z_TOP_KICAD = 1.51  # board body top in the KiCad 3D export (KiCad models the dielectric; finished board 1.6 nominal)


def _get(node, key):
    return next((x for x in node if isinstance(x, list) and x and x[0] == key), None)


def _items(tree, kind):
    return [x for x in tree if isinstance(x, list) and x and x[0] == kind]


def _ref(fp):
    return next(p[2] for p in fp if isinstance(p, list) and p[:2] == ["property", "Reference"])


def _xy(node):
    return float(node[1]), float(node[2])


class Board:
    def __init__(self, text: str):
        t = parse(text)
        self.thickness = float(_get(_get(t, "general"), "thickness")[1])
        pts = [
            _xy(_get(s, k))
            for s in _items(t, "gr_line")
            if _get(s, "layer")[1] == "Edge.Cuts"
            for k in ("start", "end")
        ]
        xs, ys = sorted({p[0] for p in pts}), sorted({p[1] for p in pts})
        assert len(xs) == 2 and len(ys) == 2 and xs[0] == 0 and ys[0] == 0, "outline must be a rectangle at 0,0"
        self.w, self.length = xs[1], ys[1]
        self.footprints = {_ref(fp): fp for fp in _items(t, "footprint")}
        self.user1 = [g for g in t if isinstance(g, list) and g and g[0].startswith("gr_") and _layer(g) == "User.1"]
        self.bmask = [g for g in _items(t, "gr_rect") if _layer(g) == "B.Mask"]

    def s(self, x, y):  # KiCad -> STL frame
        return round(x, 4), round(self.length - y, 4)

    def place(self, ref):
        at = _get(self.footprints[ref], "at")
        return float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0

    def local_to_board(self, ref, p):  # KiCad: y down, footprint rotation counter-clockwise on screen
        fx, fy, rot = self.place(ref)
        a = math.radians(rot)
        return fx + p[0] * math.cos(a) + p[1] * math.sin(a), fy - p[0] * math.sin(a) + p[1] * math.cos(a)

    def pad_xy(self, ref, pad):
        return self.local_to_board(ref, _xy(_get(pad, "at")))

    def holes(self):
        """(x, y, d) in the STL frame for every footprint drill hole (vias excluded: not mechanical)."""
        out = []
        for ref, fp in self.footprints.items():
            for pad in _items(fp, "pad"):
                drill = _get(pad, "drill")
                if drill and len(drill) > 1 and drill[1] != "oval":
                    out.append((*self.s(*self.pad_xy(ref, pad)), float(drill[1])))
        return sorted(out)


def _layer(g):
    lay = _get(g, "layer")
    return lay[1] if lay else None


# ---------------------------------------------------------------- OpenSCAD sources
def _label(x, y, text, size=2.2, halign="center"):
    return (
        f"  translate([{x:.3f}, {y:.3f}, T - E]) linear_extrude(E + 1) "
        f'text("{text}", size={size}, font="Liberation Sans:style=Bold", halign="{halign}", valign="center");\n'
    )


def _groove_line(a, b, w=0.5):
    (x0, y0), (x1, y1) = a, b
    dot = "translate([{}, {}]) circle(d={}, $fn=8);"
    ends = f"{dot.format(x0, y0, w)} {dot.format(x1, y1, w)}"
    return f"  translate([0, 0, T - E]) linear_extrude(E + 1) hull() {{ {ends} }}\n"


def _groove_rect(a, b, w=0.5):
    (x0, y0), (x1, y1) = a, b
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return "".join(_groove_line(c[i], c[(i + 1) % 4], w) for i in range(4))


def _groove_circle(c, r, w=0.5):
    return (
        f"  translate([{c[0]}, {c[1]}, T - E]) linear_extrude(E + 1) "
        f"difference() {{ circle(r={r + w / 2}, $fn=48); circle(r={r - w / 2}, $fn=48); }}\n"
    )


LABELS = {  # ref -> text, offset (KiCad mm) from the footprint origin
    "H1": ("H1", (0.0, -3.6)),
    "H2": ("H2", (0.0, -3.6)),
    "H3": ("H3", (0.0, 3.6)),
    "H4": ("H4", (0.0, 3.6)),
    "J101": ("J101 M6", (1.5, 8.2)),
    "J102": ("J102 M6", (-11.0, 0.0)),
    "J103": ("J103", (0.0, 4.0)),
    "J104": ("J104", (6.5, 0.0)),
    "J105": ("J105", (0.0, 4.6)),
    "J106": ("J106", (6.5, 0.0)),
    "J201": ("NTC1", (0.0, 4.8)),
    "J202": ("NTC2", (0.0, 4.8)),
}


def dummy_scad(b: Board) -> str:
    s = "// LC200 rev. A RC1 PCB dummy 1:1, generated by mech_rev_a.py from lc200.kicad_pcb. Do not edit.\n"
    s += f"T = {b.thickness};\nE = {ENGRAVE};\n"
    s += "difference() {\n"
    s += f"  cube([{b.w}, {b.length}, T]);\n"
    for x, y, d in b.holes():
        s += f"  translate([{x}, {y}, -1]) cylinder(d={d}, h=T + 2, $fn={64 if d >= 2 else 24});\n"
    for ref, (text, (dx, dy)) in LABELS.items():
        fx, fy, _ = b.place(ref)
        s += _label(*b.s(fx + dx, fy + dy), text)
    s += _label(*b.s(b.w / 2, 2.6 + 9.0), "SYS", 3.0)
    s += _label(*b.s(b.w / 2, b.length - 3.0), "LC200 rev A RC1  1:1  TOP", 2.4)
    for y in (G.BARRIER_Y - G.BARRIER_GAP / 2, G.BARRIER_Y + G.BARRIER_GAP / 2):  # barrier band, dashed
        for x0 in range(6, int(b.w) - 6, 4):
            s += _groove_line(b.s(x0, y), b.s(x0 + 2, y), 0.3)
    for g in b.user1:  # proposed resistor pair position (body, lips, lip holes, wires) as seen from above
        if g[0] == "gr_rect":
            s += _groove_rect(b.s(*_xy(_get(g, "start"))), b.s(*_xy(_get(g, "end"))))
        elif g[0] == "gr_line":
            s += _groove_line(b.s(*_xy(_get(g, "start"))), b.s(*_xy(_get(g, "end"))), 0.8)
        elif g[0] == "gr_circle":
            c, e = _xy(_get(g, "center")), _xy(_get(g, "end"))
            s += _groove_circle(b.s(*c), math.dist(c, e))
    return s + "}\n"


def template_scad() -> str:
    y0 = WIRE_STUB  # body starts here; wires occupy 0..y0 and y0+BODY_L..TOTAL_L
    s = "// Resistor pair template 1:1 (42 x 85 mm), generated by mech_rev_a.py. Hole positions DERIVED, PROVISIONAL.\n"
    s += f"T = {TEMPLATE_T};\nE = {ENGRAVE};\n"
    s += "difference() {\n"
    s += f"  cube([{PAIR_W}, {TOTAL_L}, T]);\n"
    for x in (HOLE_FROM_LIP_EDGE, PAIR_W - HOLE_FROM_LIP_EDGE):
        for y in (y0 + HOLE_FROM_BODY_END, y0 + BODY_L - HOLE_FROM_BODY_END):
            s += f"  translate([{x}, {round(y, 3)}, -1]) cylinder(d={LIP_HOLE_D}, h=T + 2, $fn=48);\n"
    s += _groove_rect((0.6, y0), (PAIR_W - 0.6, y0 + BODY_L))
    for x in (LIP_W, PAIR_W / 2, PAIR_W - LIP_W):
        s += _groove_line((x, y0), (x, y0 + BODY_L), 0.4)
    for cx in PROFILE_CENTRES:  # assumed wire exits and NTC contact point (middle of the body)
        s += _groove_line((cx, 0.5), (cx, y0), 0.8)
        s += _groove_line((cx, y0 + BODY_L), (cx, TOTAL_L - 0.5), 0.8)
        s += _groove_line((cx - 2, y0 + BODY_L / 2), (cx + 2, y0 + BODY_L / 2), 0.5)
        s += _groove_line((cx, y0 + BODY_L / 2 - 2), (cx, y0 + BODY_L / 2 + 2), 0.5)
    s += _label(PAIR_W / 2, y0 + BODY_L / 2 + 9, "VOORLOPIG", 2.6)
    s += _label(PAIR_W / 2, y0 + BODY_L / 2 - 9, "gaten afgeleid", 2.0)
    s += _label(PAIR_W / 2, y0 + 4, "RES_LO", 2.0)  # same orientation as the PCB dummy: RES_HI on top
    s += _label(PAIR_W / 2, y0 + BODY_L - 4, "RES_HI", 2.0)
    return s + "}\n"


def keepout_scad(b: Board, z_top: float) -> str:
    """Keep-out volumes and placeholder bodies, same frame as the KiCad export (board underside z = 0)."""
    s = "// LC200 rev. A RC1 keep-out volumes (PROPOSED) and ASSUME bodies for parts without a 3D model.\n"
    s += f"Z = {z_top};\nunion() {{\n"
    for ref, (d, up, down) in KEEPOUT.items():
        x, y = b.s(*b.place(ref)[:2])
        s += f"  translate([{x}, {y}, -{down}]) cylinder(d={d}, h={down + z_top + up}, $fn=48);\n"
    for ref in ("J201", "J202"):
        pads = [b.s(*b.pad_xy(ref, p)) for p in _items(b.footprints[ref], "pad")]
        cx, cy = (sum(p[0] for p in pads) / len(pads), sum(p[1] for p in pads) / len(pads))
        d, depth = NTC_COLUMN
        s += f"  translate([{round(cx, 3)}, {round(cy, 3)}, -{depth}]) cylinder(d={d}, h={depth}, $fn=48);\n"
    for ref, h in NO_MODEL_BODY.items():
        fp = b.footprints[ref]
        crt = [g for g in _items(fp, "fp_rect") if _layer(g) == "F.CrtYd"][0]
        corners = [b.local_to_board(ref, _xy(_get(crt, k))) for k in ("start", "end")]
        (x0, y0), (x1, y1) = (b.s(*corners[0]), b.s(*corners[1]))
        s += (
            f"  translate([{min(x0, x1)}, {min(y0, y1)}, Z]) "
            f"cube([{round(abs(x1 - x0), 3)}, {round(abs(y1 - y0), 3)}, {h}]);\n"
        )
    for pad in _items(b.footprints["PS401"], "pad"):
        x, y = b.s(*b.pad_xy("PS401", pad))
        s += f"  translate([{x}, {y}, -{THT_PROTRUSION}]) cylinder(d=1.0, h={THT_PROTRUSION}, $fn=12);\n"
    for g in b.bmask:  # CA-33 gap pad reservation, 0.5 mm
        (x0, y0), (x1, y1) = b.s(*_xy(_get(g, "start"))), b.s(*_xy(_get(g, "end")))
        dx, dy = round(abs(x1 - x0), 3), round(abs(y1 - y0), 3)
        s += f"  translate([{min(x0, x1)}, {min(y0, y1)}, -0.5]) cube([{dx}, {dy}, 0.5]);\n"
    return s + "}\n"


# ---------------------------------------------------------------- STL handling
def read_stl(path: Path) -> list[tuple]:
    """Triangles from an ASCII or binary STL."""
    data = path.read_bytes()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        v = [tuple(map(float, ln.split()[1:4])) for ln in data.decode().splitlines() if ln.strip().startswith("vertex")]
        return [(v[i], v[i + 1], v[i + 2]) for i in range(0, len(v), 3)]
    n = struct.unpack_from("<I", data, 80)[0]
    tris = []
    for i in range(n):
        f = struct.unpack_from("<12f", data, 84 + 50 * i)
        tris.append((f[3:6], f[6:9], f[9:12]))
    return tris


def _canonical(tris):
    """Sorted triangles, each rotated cyclically to start at its smallest vertex (winding kept): OpenSCAD/CGAL
    emits the same geometry in a run-dependent order, this makes the STL bytes reproducible."""
    out = []
    for t in tris:
        i = min(range(3), key=lambda k: t[k])
        out.append(tuple(tuple(t[(i + k) % 3]) for k in range(3)))
    return sorted(out)


def write_stl(path: Path, tris: list[tuple], header: str):
    tris = _canonical(tris)
    with open(path, "wb") as f:
        f.write(header.encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            u = [b[i] - a[i] for i in range(3)]
            w = [c[i] - a[i] for i in range(3)]
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            m = math.sqrt(sum(x * x for x in n)) or 1.0
            f.write(struct.pack("<12fH", *(x / m for x in n), *a, *b, *c, 0))


def bbox(tris):
    pts = [p for t in tris for p in t]
    return tuple((min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3))


def openscad(scad: Path, stl: Path):
    subprocess.run(["openscad", "-o", str(stl), str(scad)], check=True, capture_output=True)


def kicad_parts(b: Board, stl: Path):
    """KiCad 3D models of all populated parts except the NTC pin-header placeholders (J201/J202)."""
    refs = sorted(r for r, fp in b.footprints.items() if _get(fp, "model") and r not in ("J201", "J202"))
    subprocess.run(
        ["kicad-cli", "pcb", "export", "stl", "--no-dnp", "--drill-origin", "--subst-models", "-f",
         "--component-filter", ",".join(refs), "-o", str(stl), str(PCB)],
        check=True, capture_output=True,
    )  # fmt: skip


def scad_sources(b: Board) -> dict[str, str]:
    return {
        "lc200-rev-a-rc1_pcb-dummy.scad": dummy_scad(b),
        "lc200-rev-a-rc1_pair-template.scad": template_scad(),
        "lc200-rev-a-rc1_envelope-keepouts.scad": keepout_scad(b, Z_TOP_KICAD),
    }


def main():
    b = Board(PCB.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        kicad_parts(b, t / "parts.stl")
        for name, text in scad_sources(b).items():
            (OUT / name).write_text(text)
            openscad(OUT / name, t / name.replace(".scad", ".stl"))
        for name in ("pcb-dummy", "pair-template"):
            tris = read_stl(t / f"lc200-rev-a-rc1_{name}.stl")
            write_stl(OUT / f"lc200-rev-a-rc1_{name}.stl", tris, f"LC200 rev A RC1 {name} 1:1 mm")
        env = read_stl(t / "parts.stl") + read_stl(t / "lc200-rev-a-rc1_envelope-keepouts.stl")
        write_stl(OUT / "lc200-rev-a-rc1_envelope.stl", env, "LC200 rev A RC1 envelope 1:1 mm (not for fit)")
    for f in sorted(OUT.glob("*.stl")):
        (x, y, z) = bbox(read_stl(f))
        print(f"{f.name}: x {x[0]:.2f}..{x[1]:.2f}  y {y[0]:.2f}..{y[1]:.2f}  z {z[0]:.2f}..{z[1]:.2f} mm")


if __name__ == "__main__":
    main()
