#!/usr/bin/env python3
# ruff: noqa: E501  (OpenSCAD source lines are generated as single strings)
"""1:1 STL set of the LC200 RC2 module, derived from the design files (HW-013 §10). Needs kicad-cli and openscad.

    python3 hardware/lc200/kicad/tools/stl_rc2.py      (system python: pcbnew for the courtyards)

Output in hardware/lc200/mech/lc200-rc2-stl/, all in one ASSEMBLY frame (mm):
  x = board x, y = 82.5 - board y (KiCad drill origin at the board's far corner), z = up from the heatsink face.
- lc200-rc2_power.stl / _controller.stl: board + KiCad 3D models, from the committed .kicad_pcb (placement stage)
- lc200-rc2_frame.stl: the bracket frame (bracket_rc2.py), incl. the pocket for the bolt of tower L
- lc200-rc2_resistors_REFERENCE.stl: the resistor pair from its measured dimensions (mech_rev_a), wires ASSUME
- lc200-rc2_*_VOORLOPIG.stl: parts not yet chosen (O-21, HW-012): towers, sockets, bridge, TSW pins, BCS bodies
- lc200-rc2_lid_VOORLOPIG.stl: lid at 70 mm as a patch panel
- lc200-rc2_assembly.stl: everything above in one file (the lid excluded)
- lc200-rc2_placement-jig.stl (+ two halves for a 256 mm bed): ten pair cut-outs on the heatsink face, module
  envelopes engraved; lc200-rc2_10x-envelope.stl: ten 70 mm module envelopes on the heatsink, for scan fitting
Heatsink size and every VOORLOPIG part are parameters (VERIFY), see panel_rc2.py and config_modes.py.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bracket_rc2 as BR  # noqa: E402
import config_modes as CM  # noqa: E402
import mech_rev_a as M  # noqa: E402
import panel_rc2 as PN  # noqa: E402
import stack_study as S  # noqa: E402
from check_netlist import parse  # noqa: E402

TOOLS = Path(__file__).parent
RC2 = TOOLS.parents[1] / "kicad-rc2"
OUT = TOOLS.parents[1] / "mech" / "lc200-rc2-stl"
L, W = BR.BOARD_L, BR.BOARD_W
PX, Y0 = (W - M.PAIR_W) / 2, (L - M.BODY_L) / 2
PCB_T = S.HEIGHT["power_pcb"][0]
Z_PWR = sum(S.HEIGHT[k][0] for k in ("pair_profile", "gap_under_power_board"))  # 27.3
Z_CTRL = Z_PWR + PCB_T + S.HEIGHT["board_gap"][0]  # 48.9
LID_Z = S.HOUSING_INNER
NO_MODEL = {"power": ("J701A", "J701B", "J201", "J202"), "controller": ("J702A", "J702B")}  # J201/J202: NTC
# pin-header placeholders (as in RC1); J70x drawn as VOORLOPIG parts instead
BODIES = {  # parts without a KiCad 3D model: courtyard box x height above the board top (ASSUME, VOORLOPIG)
    "power": {"RS101": M.NO_MODEL_BODY["RS101"]},
    "controller": {"PS401": M.NO_MODEL_BODY["PS401"], "J303": S.HEIGHT["system_connector_and_plug"][0]},
}


def w(bx, by):
    """Board coordinates -> assembly frame."""
    return bx, L - by


def kicad_board(board: str, pcb: Path, stl: Path):
    refs = []
    for fp in parse(pcb.read_text())[1:]:
        if isinstance(fp, list) and fp and fp[0] == "footprint":
            ref = next((x[2] for x in fp if isinstance(x, list) and x[:2] == ["property", "Reference"]), None)
            if ref and ref not in NO_MODEL[board] and any(isinstance(x, list) and x[0] == "model" for x in fp):
                refs.append(ref)
    subprocess.run(
        ["kicad-cli", "pcb", "export", "stl", "--drill-origin", "--subst-models", "--no-dnp", "-f",
         "--component-filter", ",".join(sorted(refs)), "-o", str(stl), str(pcb)],
        check=True, capture_output=True,
    )  # fmt: skip


def pair_to_assembly() -> str:
    """multmatrix taking pair coordinates (bracket_rc2 / mech_rev_a) into the assembly frame (one mirror in y)."""
    return f"multmatrix([[1,0,0,{PX}],[0,-1,0,{L - Y0}],[0,0,1,0],[0,0,0,1]])"


def resistors_scad() -> str:
    s = f"// Resistor pair, REFERENCE geometry from measured dimensions (mech_rev_a); wire routing ASSUME.\n{pair_to_assembly()} {{\n"
    for x0 in (M.LIP_W, M.LIP_W + M.PROFILE):
        s += f"  translate([{x0}, 0, 0]) cube([{M.PROFILE}, {M.BODY_L}, {M.PROFILE}]);\n"
    for x0 in (0, M.PAIR_W - M.LIP_W):
        s += f"  translate([{x0}, 0, 0]) cube([{M.LIP_W}, {M.BODY_L}, {BR.LIP_T}]);\n"
    s += "}\n"
    pads = {"A": [(x + PX, Y0 - BR.wire_pad_from_body()) for x in M.PROFILE_CENTRES]}
    d = BR.WIRE_PAD_B_SHIFT
    pads["B"] = [(M.PROFILE_CENTRES[0] + PX - d, L - Y0 + BR.wire_pad_from_body()),
                 (M.PROFILE_CENTRES[1] + PX + d, L - Y0 + BR.wire_pad_from_body())]  # fmt: skip
    for end, pts in pads.items():
        for (bx, by), cx in zip(pts, M.PROFILE_CENTRES, strict=True):
            ex, ey = w(cx + PX, Y0 if end == "A" else L - Y0)
            px, py = w(bx, by)
            z = M.PROFILE / 2
            s += f"hull() {{ translate([{ex}, {ey}, {z}]) sphere(d=3.5, $fn=16); translate([{px}, {py}, {z}]) sphere(d=3.5, $fn=16); }}\n"
            s += f"translate([{px}, {py}, {z}]) cylinder(d=3.5, h={Z_PWR - z}, $fn=16);\n"
    return s


def provisional_scad() -> str:
    """VOORLOPIG (O-21, HW-012): towers, bolts, socket collars, bridge, TSW pins, BCS bodies. Sizes ASSUME."""
    hex_d = 10.0 / 0.8660254  # 10 AF
    s = "// VOORLOPIG: not yet chosen parts, sizes ASSUME (HW-013 §10). Replace with the bought parts.\n"
    for t, (bx, by) in CM.TERMINALS.items():
        x, y = w(bx, by)
        s += f"translate([{x}, {y}, 0]) {{\n"
        s += f"  translate([0, 0, {Z_PWR + PCB_T}]) difference() {{ cylinder(d={hex_d:.3f}, h={Z_CTRL - Z_PWR - PCB_T}, $fn=6); translate([0,0,-1]) cylinder(d=5, h=30, $fn=24); }}\n"
        s += f"  translate([0, 0, {Z_PWR - BR.TOWER_BOLT_HEAD_H}]) cylinder(d={BR.TOWER_BOLT_HEAD_D}, h={BR.TOWER_BOLT_HEAD_H}, $fn=32);\n"
        s += f"  translate([0, 0, {Z_CTRL}]) difference() {{ cylinder(d={CM.SOCKET_COLLAR_D}, h={PCB_T + 5}, $fn=48); translate([0,0,2]) cylinder(d=4, h=10, $fn=24); }}\n"
        s += f'  translate([0, 0, {Z_CTRL + PCB_T + 5}]) linear_extrude(0.6) text("{t}", size=5, halign="center", valign="center");\n}}\n'
    (ax, ay), (bx_, by_) = w(*CM.TERMINALS["A"]), w(*CM.TERMINALS["B"])
    zb = Z_CTRL + PCB_T + 5
    s += "// bridge on A-B (shape after Vincent's photo, ASSUME): bar 9 x 6, stacking stem d 8 x 22, pins d 4\n"
    s += f"hull() {{ translate([{ax}, {ay}, {zb + 3}]) cube([9, 9, 6], center=true); translate([{bx_}, {by_}, {zb + 3}]) cube([9, 9, 6], center=true); }}\n"
    s += f"translate([{ax}, {ay}, {zb + 6}]) cylinder(d=8, h=22, $fn=32);\n"
    for x, y in ((ax, ay), (bx_, by_)):
        s += f"translate([{x}, {y}, {zb - 4}]) cylinder(d=4, h=4, $fn=24);\n"
    s += (
        "// HW-012: TSW-1xx-20 (body 2.54, post 25.91, tail 3) on the power board, BCS-1xx-PE-BE bodies (7.37) on top\n"
    )
    for half, (px1, py1) in CM.B2B.items():
        n = 7 if half == "A" else 6
        x0, y0 = w(px1 - 1.27, py1 - 1.27 + n * 2.54)
        s += f"translate([{x0}, {y0}, {Z_PWR + PCB_T}]) cube([5.08, {n * 2.54}, 2.54]);\n"
        s += f"translate([{x0 - 0.5}, {y0 - 0.5}, {Z_CTRL + PCB_T}]) cube([6.08, {n * 2.54 + 1}, {S.BCS_BODY}]);\n"
        for r in (0, 1):
            for i in range(n):
                x, y = w(px1 + 2.54 * r, py1 + 2.54 * i)
                s += f"translate([{x - 0.32}, {y - 0.32}, {Z_PWR - 3}]) cube([0.64, 0.64, {3 + PCB_T + S.TSW_BODY + S.TSW_POST['-20']}]);\n"
    return s


def bodies_scad() -> str:
    """VOORLOPIG blocks for parts without a 3D model: courtyard box from the .kicad_pcb, height ASSUME."""
    import pcbnew

    s = "// VOORLOPIG bodies for parts without a KiCad 3D model (courtyard x ASSUME height)\n"
    for board, pcb, z in (("power", RC2 / "power" / "lc200_power.kicad_pcb", Z_PWR),
                          ("controller", RC2 / "controller" / "lc200_ctrl.kicad_pcb", Z_CTRL)):  # fmt: skip
        b = pcbnew.LoadBoard(str(pcb))
        for ref, h in BODIES[board].items():
            bb = b.FindFootprintByReference(ref).GetCourtyard(pcbnew.F_Cu).BBox()
            x0, x1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())
            y0, y1 = L - pcbnew.ToMM(bb.GetBottom()), L - pcbnew.ToMM(bb.GetTop())
            s += f"translate([{x0:.2f}, {y0:.2f}, {z + PCB_T}]) cube([{x1 - x0:.2f}, {y1 - y0:.2f}, {h}]);  // {ref}\n"
    return s


def lid_scad() -> str:
    s = "// VOORLOPIG lid as patch panel at the housing height, holes over the three sockets (HW-013 §8)\n"
    s += f"difference() {{ translate([-3, -3, {LID_Z}]) cube([{W + 6}, {L + 6}, 2]);\n"
    for bx, by in CM.TERMINALS.values():
        x, y = w(bx, by)
        s += f"  translate([{x}, {y}, {LID_Z - 1}]) cylinder(d={CM.SOCKET_COLLAR_D + 2}, h=4, $fn=48);\n"
    return s + "}\n"


def jig_scad(t: float = 2.0, part: str = "all") -> str:
    """Placement jig on the heatsink face: cut-outs for the ten resistor pairs (lips included, +0.5 per side),
    module envelopes engraved, module names and an arrow to the A end. part: all / left / right (X halves)."""
    mods = PN.layout()
    s = f"// LC200 RC2 placement jig, heatsink {PN.HS_L} x {PN.HS_W} (VERIFY), generated by stl_rc2.py\n"
    s += "intersection() {\ndifference() {\n"
    s += f"  cube([{PN.HS_L}, {PN.HS_W}, {t}]);\n"
    for m in mods:
        f = m["f"]
        c = [f(PX - 0.5, Y0 - 0.5), f(PX + M.PAIR_W + 0.5, Y0 + M.BODY_L + 0.5)]
        x0, y0 = min(p[0] for p in c), min(p[1] for p in c)
        x1, y1 = max(p[0] for p in c), max(p[1] for p in c)
        s += f"  translate([{x0}, {y0}, -1]) cube([{x1 - x0}, {y1 - y0}, {t + 2}]);\n"
        rx0, ry0, rx1, ry1 = m["rect"]
        s += f"  translate([{rx0}, {ry0}, {t - 0.4}]) difference() {{ cube([{rx1 - rx0}, {ry1 - ry0}, 1]); translate([0.5, 0.5, -1]) cube([{rx1 - rx0 - 1}, {ry1 - ry0 - 1}, 3]); }}\n"
        ax, ay = f(W / 2, 3.0)
        s += f'  translate([{ax}, {ay}, {t - 0.4}]) linear_extrude(1) text("{m["name"]} A", size=2.5, halign="center", valign="center");\n'
    s += "}\n"
    half = {"all": (0, PN.HS_L), "left": (0, PN.HS_L / 2), "right": (PN.HS_L / 2, PN.HS_L)}[part]
    s += f"translate([{half[0]}, -1, -1]) cube([{half[1] - half[0]}, {PN.HS_W + 2}, {t + 2}]);\n}}\n"
    return s


def envelopes_scad() -> str:
    s = f"// Ten module envelopes (board footprint x {LID_Z} mm) on the heatsink {PN.HS_L} x {PN.HS_W} (VERIFY)\n"
    s += f"translate([0, 0, -5]) cube([{PN.HS_L}, {PN.HS_W}, 5]);\n"
    for m in PN.layout():
        x0, y0, x1, y1 = m["rect"]
        s += f"translate([{x0}, {y0}, 0]) cube([{x1 - x0}, {y1 - y0}, {LID_Z}]);\n"
    return s


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = {}
        for board, pcb in (("power", RC2 / "power" / "lc200_power.kicad_pcb"),
                           ("controller", RC2 / "controller" / "lc200_ctrl.kicad_pcb")):  # fmt: skip
            raw = tmp / f"{board}.stl"
            kicad_board(board, pcb, raw)
            z = Z_PWR if board == "power" else Z_CTRL
            (tmp / f"{board}.scad").write_text(f'translate([0, 0, {z}]) import("{raw}");\n')
            parts[board] = tmp / f"{board}.scad"
        (tmp / "frame.scad").write_text(f'{pair_to_assembly()} import("{BR.OUT / "lc200-rc2_frame.stl"}");\n')
        parts["frame"] = tmp / "frame.scad"
        sources = {"resistors_REFERENCE": resistors_scad(),
                   "provisional_VOORLOPIG": provisional_scad() + bodies_scad(),
                   "lid_VOORLOPIG": lid_scad(), "placement-jig": jig_scad(), "placement-jig_left": jig_scad(part="left"),
                   "placement-jig_right": jig_scad(part="right"), "10x-envelope": envelopes_scad()}  # fmt: skip
        for name, src in sources.items():
            (tmp / f"{name}.scad").write_text(src)
            parts[name] = tmp / f"{name}.scad"
        asm = [k for k in ("frame", "resistors_REFERENCE", "power", "provisional_VOORLOPIG", "controller")]
        (tmp / "assembly.scad").write_text("".join(f"include <{parts[k]}>\n" for k in asm))
        parts["assembly"] = tmp / "assembly.scad"
        for name, scad in parts.items():
            stl = tmp / f"{name}.out.stl"
            M.openscad(scad, stl)
            tris = M.read_stl(stl)
            M.write_stl(OUT / f"lc200-rc2_{name}.stl", tris, f"LC200 RC2 {name} 1:1 mm")
            print(f"{name:24s} {len(tris):7d} triangles  bbox {M.bbox(tris)}")
        for name in ("provisional_VOORLOPIG", "lid_VOORLOPIG", "placement-jig", "10x-envelope", "resistors_REFERENCE"):
            (OUT / f"{name}.scad").write_text(sources[name])  # small parametric sources next to the STLs


if __name__ == "__main__":
    main()
