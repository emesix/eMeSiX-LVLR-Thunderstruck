#!/usr/bin/env python3
"""Printed assembly bracket for the LC200 RC2 resistor pair (HW-010 §11), plus heatsink drill jig and insert coupon.

    python3 hardware/lc200/kicad/tools/bracket_rc2.py      # needs openscad

Writes hardware/lc200/mech/lc200-rc2-bracket/ (scad + reproducible STL).

Vincent 13-12: the frame IS in the clamping path. Its rails carry a 5 mm flange that lies on the lips; the four M3
screws clamp flange + lip onto the tapped heatsink, so the frame, both resistors and the heatsink become one unit.
Risk: plastic under a screw head creeps when hot (HW-010 §11: material, re-torque after the first heat run).
The PCB sits on a square neck in the middle of each platform.
Frame: mm, x across the pair (0..42), y along (body 0..60), z up from the heatsink.
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mech_rev_a as M  # noqa: E402

OUT = M.KICAD.parent / "mech" / "lc200-rc2-bracket"

LIP_T = 1.75  # MEASURED (Vincent 13-12)
BODY_W = M.PROFILE  # MEASURED 15 x 15 per resistor; 6 + 15 + 15 + 6 = 42
LUG_Z = M.PROFILE / 2  # ASSUME lug leaves the middle of the end face (photos 13-12)
LUG_SLOT = M.LUG_D + 2 * 0.5  # round 2 mm lead (MEASURED) + 0.5 per side; slot is open at the bottom
SCREW_HEAD_D = 6.0  # ASSUME M3 pan/cheese head <= 6 mm

CLR = 0.2  # PROPOSED fit clearance per side
SLEEVE = 4.0  # PROPOSED overlap onto the bodies; must stay clear of the lip screw heads
GAP_END = 1.5  # PROPOSED room for the end cap between end face and end wall
WALL_END = 4.5  # PROPOSED end wall thickness
SIDE_T = 2.5  # PROPOSED rail / side wall thickness, OUTSIDE the lip edge (bolts stay free inboard)
RAIL_H = 8.0  # PROPOSED height of the longitudinal rails that join both clamps into one frame
FLANGE_W = 5.0  # Vincent 13-12: rail turns inward over the lip, 5 mm (lip is 6: 1 mm clear of the body)
FLANGE_T = 2.5  # PROPOSED flange thickness under the screw head
FLANGE_HOLE_D = 3.4  # M3 clearance hole (ISO 273 medium)
CEIL_PRELOAD = 0.2  # PROPOSED ceiling sits this much LOW: tightening the flange screws presses the bodies down
TOP_T = 6.0  # PROPOSED platform thickness (insert depth + floor); also the coupon height
CEIL_T = 2.5  # PROPOSED clamp ceiling on the bodies
SQUEEZE = 0.15  # PROPOSED interference per side on the lip edges: presses the two resistors together
NECK_H = 4.0  # PROPOSED neck between clamp and platform (Vincent 13-12: narrow, then wide again for the PCB)
NECK = 6.0  # PROPOSED square neck, centred under the platform (Vincent 13-12: as wide as it is thick)
LIFT = 0.5  # PROPOSED: no part of the frame comes closer than this to the heatsink plane
INSERT_D = 4.0  # ASSUME M3 heat-set insert hole; check with the coupon / insert datasheet
INSERT_DEPTH = 5.5  # ASSUME
INSERT_X = (4.0, M.PAIR_W - 4.0)  # PROPOSED: standoff columns through both boards; 26 mm free between for SATA
INSERT_Y = -1.0  # PROPOSED, middle of the platform (= PLAT_Y)
JIG_T = 3.0  # PROPOSED drill jig thickness
JIG_HOLE_D = 2.5  # M3 tap drill
COUPON_HOLES = (3.8, 4.0, 4.2)
WIRE_PAD_B_SHIFT = 1.75  # PROPOSED HW-013 §9: B-end wire pads bent 1.75 mm outward, tower L between them
TOWER_BOLT_HEAD_D = 10.5  # ASSUME ISO 7380-1 M6 button head (dk), bolt under tower L (HW-013 §9)
TOWER_BOLT_HEAD_H = 3.3  # ASSUME ISO 7380-1 M6 (k)
AIR_WALL = 2.0  # PROPOSED HW-014 §5: wall left around inserts and the tower pocket by the platform air windows
AIR_SKIN = 2.0  # PROPOSED HW-014 §5: platform skin left under the PCB above an air window

X0 = -(CLR + SIDE_T)  # outer face of the rails / side walls (frame is 42 + 2 x 2.7 wide)
X1 = M.PAIR_W - X0
PLAT_X = (0.0, M.PAIR_W)  # PCB platform over the full 42 mm; ends at y = SLEEVE, clear of the lip screw heads
Y_OUT = -(GAP_END + WALL_END)  # outer face of the end wall
Z_TOP = M.PROFILE - CEIL_PRELOAD  # underside of the clamp ceiling (preloaded onto the bodies)
PLAT_Y = Y_OUT + (SLEEVE - Y_OUT) / 2  # centre of the platform along the pair
Z_PLAT = Z_TOP + CEIL_T + NECK_H  # underside of the PCB platform
Z_PCB = Z_PLAT + TOP_T  # underside of the power board


PAD_D = 6.0  # J103-J106 wire pad (generate.py SolderWire footprint)
EDGE = 1.0  # PROPOSED copper-to-edge margin beyond the wire pad


BOARD_L = 82.5  # REQ user 13-12: 80..82.5; the wires are bent inward so the boards fit end to end on the heatsink
BOARD_W = 50.0  # REQ user 13-12: 4 mm overhang per side over the 42 mm pair is fine


def power_board_length() -> float:
    """RC2 board length (both boards). Was 87.5 with the wire pads straight above the lead holes (HW-010 §11)."""
    return BOARD_L


def wire_pad_from_body() -> float:
    """Distance from the resistor body end to the centre of J103..J106 (pad at EDGE from the board end)."""
    return (BOARD_L - M.BODY_L) / 2 - EDGE - PAD_D / 2


def heatsink_fit(length: float = BOARD_L, width: float = BOARD_W, hs_l: float = 300.0, hs_w: float = 170.0) -> dict:
    """Free space for the 3 / 2x2 / 3 arrangement (HW-002 §1): two outer columns of three boards across, a 2 x 2 block
    of boards lengthwise in the middle. Heatsink size is VERIFY (HW-001 §2, ~300 x 170, usable flat area unmeasured)."""
    return {
        "middle_across": hs_w - 2 * length,  # two boards end to end across the heatsink: the binding dimension
        "outer_across": hs_w - 3 * width,  # three boards side by side in an outer column
        "along": hs_l - (2 * length + 2 * width),  # outer column, 2 middle columns, outer column
    }


def lip_holes():
    return [
        (x, y)
        for x in (M.HOLE_FROM_LIP_EDGE, M.PAIR_W - M.HOLE_FROM_LIP_EDGE)
        for y in (M.HOLE_FROM_BODY_END, M.BODY_L - M.HOLE_FROM_BODY_END)
    ]


def sleeve_clear_of_screw_heads() -> float:
    """Distance (mm) between the end of the sleeve and the nearest lip screw head."""
    return M.HOLE_FROM_BODY_END - SCREW_HEAD_D / 2 - SLEEVE


def neck_ratio() -> float:
    """Heat-path cross-section of the neck against the full clamp ceiling (x-y section)."""
    return NECK**2 / ((PLAT_X[1] - PLAT_X[0]) * (SLEEVE - Y_OUT))


def tower_pocket() -> tuple:
    """HW-013 §9: tower L stands over the far platform; its bolt head needs a pocket (pair x, pair y, r, depth)."""
    import config_modes as CM

    lx, ly = CM.TERMINALS["L"]
    return (lx - (BOARD_W - M.PAIR_W) / 2, ly - (BOARD_L - M.BODY_L) / 2, TOWER_BOLT_HEAD_D / 2 + 0.5, 4.0)


def frame_scad() -> str:
    s = "// LC200 RC2 bracket frame v5 (one part), generated by bracket_rc2.py.\n"
    s += "// Two end clamps joined by L-rails whose flanges lie on the lips (screwed down with the resistors);\n"
    s += "// square neck + PCB platform at each end. Print upright; supports under the flanges and platforms.\n"
    s += f"// Insert hole d={INSERT_D} depth={INSERT_DEPTH}: ASSUME (coupon).\n"
    s += f"T = {Z_PCB};\nE = 0.6;\n"
    depth = SLEEVE - Y_OUT
    pw = PLAT_X[1] - PLAT_X[0]
    s += "module clamp() {\n difference() {\n  union() {\n"
    # ceiling on both bodies; sunk 0.01 into the walls so the union shares no bare edge (manifold for slicers)
    s += f"   translate([{X0}, {Y_OUT}, {Z_TOP - 0.01}]) cube([{X1 - X0}, {depth}, {CEIL_T + 0.01}]);\n"
    s += f"   translate([{X0}, {Y_OUT}, {LIFT}]) cube([{X1 - X0}, {WALL_END}, {Z_TOP - LIFT}]);\n"  # end wall
    for left in (True, False):  # side walls outside the lip edges, light interference on the lips
        xo, xi = (X0, SQUEEZE) if left else (X1, M.PAIR_W - SQUEEZE)
        xt = -CLR if left else M.PAIR_W + CLR
        pts = [(xo, LIFT), (xi, LIFT), (xi, LIP_T), (xt, LIP_T + 0.5), (xt, Z_TOP), (xo, Z_TOP)]
        poly = ", ".join(f"[{x:.3f}, {z:.3f}]" for x, z in pts)
        s += f"   translate([0, {Y_OUT + depth}, 0]) rotate([90, 0, 0]) linear_extrude({depth}) polygon([{poly}]);\n"
    nx, ny = M.PAIR_W / 2 - NECK / 2, PLAT_Y - NECK / 2
    s += f"   translate([{nx}, {ny}, {Z_TOP + CEIL_T - 0.01}]) cube([{NECK}, {NECK}, {NECK_H + 0.02}]);\n"
    s += f"   translate([{PLAT_X[0]}, {Y_OUT}, {Z_PLAT}]) cube([{pw}, {depth}, {TOP_T}]);\n"  # PCB platform
    s += "  }\n"
    for cx in M.PROFILE_CENTRES:  # lead slots, open at the bottom
        s += f"  translate([{cx - LUG_SLOT / 2}, {Y_OUT - 1}, -1]) cube([{LUG_SLOT}, {WALL_END + 2}, {LUG_Z + 1}]);\n"
        s += (
            f"  translate([{cx}, {Y_OUT - 1}, {LUG_Z}]) rotate([-90, 0, 0]) "
            f"cylinder(d={LUG_SLOT}, h={WALL_END + 2}, $fn=48);\n"
        )
    for x in INSERT_X:
        z = Z_PCB - INSERT_DEPTH
        s += f"  translate([{x}, {INSERT_Y}, {z}]) cylinder(d={INSERT_D}, h={INSERT_DEPTH + 1}, $fn=48);\n"
    for x0, x1, z0, z1 in platform_windows():  # HW-014 §5: air windows along the pair
        size = f"[{x1 - x0}, {SLEEVE - Y_OUT + 2}, {z1 - z0 + 0.01}]"
        s += f"  translate([{x0}, {Y_OUT - 1}, {z0 - 0.01}]) cube({size});\n"
    s += " }\n}\n"
    s += "difference() {\n union() {\n  clamp();\n"
    s += f"  translate([0, {M.BODY_L}, 0]) mirror([0, 1, 0]) clamp();\n"
    rail_l = M.BODY_L - 2 * SLEEVE + 0.02
    for xa, xb in ((X0, -CLR), (M.PAIR_W + CLR, X1)):  # rails along the outside of the lips
        s += f"  translate([{xa}, {SLEEVE - 0.01}, {LIFT}]) cube([{xb - xa}, {rail_l}, {RAIL_H}]);\n"
    for xa in (-CLR - 0.01, M.PAIR_W - FLANGE_W):  # flanges lying on the lips
        w = FLANGE_W + CLR + 0.01
        s += f"  translate([{xa}, {SLEEVE - 0.01}, {LIP_T}]) cube([{w}, {rail_l}, {FLANGE_T}]);\n"
    s += " }\n"
    for x, y in lip_holes():  # the lip screws pass through the flanges
        s += f"  translate([{x}, {y}, {LIP_T - 1}]) cylinder(d={FLANGE_HOLE_D}, h={FLANGE_T + 2}, $fn=48);\n"
    px, py, r, depth = tower_pocket()  # HW-013 §9: bolt head of tower L, open towards the end of the platform
    s += f"  translate([{px}, {py}, {Z_PCB - depth}]) cylinder(r={r}, h={depth + 1}, $fn=64);\n"
    s += M._label(M.PAIR_W / 2, SLEEVE - 1.8, "LC200 RC2", 1.8)
    return s + "}\n"


def platform_windows() -> list[tuple]:
    """HW-014 §5: air windows through the PCB platform along the pair, (x0, x1, z0, z1), the same at both ends.
    They stay AIR_WALL clear of the inserts and the tower-L pocket and leave AIR_SKIN under the board; the clamp
    itself (ceiling, end wall, side walls, flanges, rails) is not touched."""
    px, _, r, _ = tower_pocket()
    x_in = (INSERT_X[0] + INSERT_D / 2 + AIR_WALL, INSERT_X[1] - INSERT_D / 2 - AIR_WALL)
    z = (Z_PLAT, Z_PCB - AIR_SKIN)
    return [(x_in[0], px - r - AIR_WALL, *z), (px + r + AIR_WALL, x_in[1], *z)]


def flow_areas() -> dict:
    """HW-014 §5: free cross-sections (mm2) of the channel between the resistor tops and the power board.
    across: perpendicular to the pair, over the free length between the sleeves (tower bolt heads ignored);
    along: through one clamp end, i.e. the band between ceiling and platform beside the neck, plus the windows."""
    band = (Z_PLAT - (Z_TOP + CEIL_T)) * (M.PAIR_W - NECK)
    windows = sum((x1 - x0) * (z1 - z0) for x0, x1, z0, z1 in platform_windows())
    return {
        "across": (Z_PCB - M.PROFILE) * (M.BODY_L - 2 * SLEEVE),
        "along_band": band,
        "along_windows": windows,
        "along": band + windows,
    }


def jig_scad() -> str:
    s = "// Heatsink drill jig 1:1, generated by bracket_rc2.py: centre-punch through the holes, drill 2.5, tap M3.\n"
    s += f"T = {JIG_T};\nE = 0.6;\n"
    s += "difference() {\n"
    s += f"  cube([{M.PAIR_W}, {M.BODY_L}, {JIG_T}]);\n"
    for x, y in lip_holes():
        s += f"  translate([{x}, {round(y, 3)}, -1]) cylinder(d={JIG_HOLE_D}, h={JIG_T + 2}, $fn=48);\n"
    for x in (M.LIP_W, M.PAIR_W / 2, M.PAIR_W - M.LIP_W):
        s += M._groove_line((x, 2), (x, M.BODY_L - 2), 0.4)
    s += M._label(M.PAIR_W / 2 - 7, M.BODY_L / 2, "BOORMAL", 2.4)
    return s + "}\n"


def coupon_scad() -> str:
    s = "// Heat-set insert test coupon, generated by bracket_rc2.py: holes 3.8 / 4.0 / 4.2 mm.\n"
    s += f"difference() {{\n  cube([30, 10, {TOP_T}]);\n"
    for i, d in enumerate(COUPON_HOLES):
        s += f"  translate([{5 + 10 * i}, 5, {TOP_T - INSERT_DEPTH}]) cylinder(d={d}, h={INSERT_DEPTH + 1}, $fn=48);\n"
    return s + "}\n"


SOURCES = {"frame.scad": frame_scad, "drill-jig.scad": jig_scad, "insert-coupon.scad": coupon_scad}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        for name, fn in SOURCES.items():
            (OUT / name).write_text(fn())
            stl = Path(t) / name.replace(".scad", ".stl")
            M.openscad(OUT / name, stl)
            tris = M.read_stl(stl)
            M.write_stl(OUT / f"lc200-rc2_{name.replace('.scad', '.stl')}", tris, f"LC200 RC2 {name} 1:1 mm")
            print(name, M.bbox(tris))


if __name__ == "__main__":
    main()
