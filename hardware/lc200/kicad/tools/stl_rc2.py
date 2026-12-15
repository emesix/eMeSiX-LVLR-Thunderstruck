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
- lc200-rc2_cooling-reservation_VOORLOPIG.stl: reserved pin-fin envelope under Q101/Q102 (HW-014 §4), not a design
- lc200-rc2_assembly.stl: everything above in one file (the lid excluded)
- lc200-rc2_placement-jig.stl (+ two halves for a 256 mm bed): ten pair cut-outs on the heatsink face, module
  envelopes engraved; lc200-rc2_10x-envelope.stl: ten 70 mm module envelopes on the heatsink, for scan fitting
- print/: separate parts for the physical test fit, flat on the bed, no supports (see print/README.md)
- MANIFEST.json: revision data: source commit, sha256 of every source and output file, tool versions
Heatsink size and every VOORLOPIG part are parameters (VERIFY), see panel_rc2.py and config_modes.py.
"""

import datetime
import hashlib
import json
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
Z_CTRL = Z_PWR + PCB_T + S.HEIGHT["board_gap"][0]  # 38.9 (HW-014; 48.9 with the 20 mm gap)
LID_Z = S.HOUSING_INNER
NO_MODEL = {"power": ("J701A", "J701B", "J201", "J202"), "controller": ("J702A", "J702B")}  # J201/J202: NTC
# pin-header placeholders (as in RC1); J70x drawn as VOORLOPIG parts instead
BODIES = {  # parts without a KiCad 3D model: courtyard box x height above the board top (ASSUME, VOORLOPIG)
    "power": {"RS101": M.NO_MODEL_BODY["RS101"]},
    "controller": {"PS401": M.NO_MODEL_BODY["PS401"], "J303": S.ABOVE_CONTROLLER["system_connector_and_plug"][0]},
}


ENVELOPE_MIN_H = 1.5  # PROPOSED: printable envelopes only for parts at least this tall (smaller ones do not matter
# for the fit and only cost print time)
SKIP_ENVELOPE = ("H", "TP", "TWR", "J101", "J102", "J107", "J103", "J104", "J105", "J106", "J701", "J702")
STANDOFF_AF = 5.5  # ASSUME M3 hex standoff F/F, across flats
SOURCES = [  # every file the STL set is derived from (MANIFEST.json, test_stl_rc2.py)
    RC2 / "power" / "lc200_power.kicad_pcb",
    RC2 / "controller" / "lc200_ctrl.kicad_pcb",
    BR.OUT / "lc200-rc2_frame.stl",
    *(TOOLS / f"{m}.py" for m in ("stl_rc2", "panel_rc2", "config_modes", "stack_study", "bracket_rc2", "mech_rev_a")),
]
PCBS = {"power": (RC2 / "power" / "lc200_power.kicad_pcb", Z_PWR),
        "controller": (RC2 / "controller" / "lc200_ctrl.kicad_pcb", Z_CTRL)}  # fmt: skip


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
    s += f"// HW-012/HW-014: TSW (body 2.54, post {S.tsw_post_target():.2f} = target for the gap, lead style VERIFY, tail 3), BCS bodies (7.37)\n"
    for half, (px1, py1) in CM.B2B.items():
        n = 7 if half == "A" else 6
        x0, y0 = w(px1 - 1.27, py1 - 1.27 + n * 2.54)
        s += f"translate([{x0}, {y0}, {Z_PWR + PCB_T}]) cube([5.08, {n * 2.54}, 2.54]);\n"
        s += f"translate([{x0 - 0.5}, {y0 - 0.5}, {Z_CTRL + PCB_T}]) cube([6.08, {n * 2.54 + 1}, {S.BCS_BODY}]);\n"
        for r in (0, 1):
            for i in range(n):
                x, y = w(px1 + 2.54 * r, py1 + 2.54 * i)
                s += f"translate([{x - 0.32}, {y - 0.32}, {Z_PWR - 3}]) cube([0.64, 0.64, {3 + PCB_T + S.TSW_BODY + S.tsw_post_target():.2f}]);\n"
    return s


# HW-014 §4: reserved, NOT designed: room for an electrically isolated pin-fin heatsink under Q101/Q102 (gap pad on
# the CA-33 mask windows, fin at CHASSIS per TS-SAFE-12). Board coordinates (x0, y0, x1, y1); height down from the
# power board underside. Pin fins: the air comes across the pair (outer columns) or along it (middle block).
FET_REFS = ("Q101", "Q102")
FIN_TO_CELL_METAL = S.ISO_CLEARANCE  # ASSUME: fin (CHASSIS) to exposed cell copper / tower bolt heads, as the barrier
FIN_TO_RESISTOR = 3.0  # PROPOSED free air between the fin tips and the resistor bodies (flow + tolerance)
FIN_ZONE = (13.1, 49.1, 33.5, 62.9)  # PROPOSED: Q101/Q102 courtyards, cut back to 4.0 from the J102 pad (x 37.5)
FIN_H = S.HEIGHT["gap_under_power_board"][0] - FIN_TO_RESISTOR  # 9.3


def cooling_reservation_scad() -> str:
    x0, y0, x1, y1 = FIN_ZONE
    (ax, ay), (bx, by) = w(x0, y1), w(x1, y0)
    s = "// VOORLOPIG reservation (HW-014 §4): pin-fin envelope under Q101/Q102, nothing designed or chosen\n"
    return s + f"translate([{ax}, {ay}, {Z_PWR - FIN_H}]) cube([{bx - ax}, {by - ay}, {FIN_H}]);\n"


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


def mount_holes(board: str = "power") -> list[tuple]:
    """H1..H4 (M3 through both boards) in board coordinates, read from the .kicad_pcb."""
    out = []
    for fp in parse(PCBS[board][0].read_text())[1:]:
        if isinstance(fp, list) and fp and fp[0] == "footprint":
            ref = next((x[2] for x in fp if isinstance(x, list) and x[:2] == ["property", "Reference"]), "")
            if ref in ("H1", "H2", "H3", "H4"):
                at = next(x for x in fp if isinstance(x, list) and x[0] == "at")
                out.append((float(at[1]), float(at[2])))
    return sorted(out)


def _hex(af: float, h: float, bore: float) -> str:
    return f"difference() {{ cylinder(d={af / 0.8660254:.3f}, h={h}, $fn=6); translate([0,0,-1]) cylinder(d={bore}, h={h + 2}, $fn=24); }}"


def standoffs_scad() -> str:
    """M3 standoffs between the boards at H1..H4 (ASSUME standard part, 20 mm = REQ board gap)."""
    s = "// M3 x 20 hex standoffs F/F between power board and controller at H1..H4 (ASSUME)\n"
    gap = Z_CTRL - Z_PWR - PCB_T
    for bx, by in mount_holes():
        x, y = w(bx, by)
        s += f"translate([{x}, {y}, {Z_PWR + PCB_T}]) {_hex(STANDOFF_AF, gap, 3.2)}\n"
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


def envelopes(board: str, raw: Path) -> list[tuple]:
    """(ref, x0, y0, x1, y1, h) per top-side part: courtyard box (pcbnew) x tallest KiCad model point inside it."""
    import pcbnew

    b = pcbnew.LoadBoard(str(PCBS[board][0]))
    tris = M.read_stl(raw)
    out = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if fp.GetLayer() != pcbnew.F_Cu or ref.startswith(SKIP_ENVELOPE):
            continue
        cy = fp.GetCourtyard(pcbnew.F_Cu)
        if cy.OutlineCount() == 0:
            continue
        bb = cy.BBox()
        x0, x1 = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())
        y0, y1 = L - pcbnew.ToMM(bb.GetBottom()), L - pcbnew.ToMM(bb.GetTop())
        h = BODIES[board].get(ref)
        if h is None:
            zs = [max(v[2] for v in t) for t in tris
                  if x0 <= sum(v[0] for v in t) / 3 <= x1 and y0 <= sum(v[1] for v in t) / 3 <= y1]  # fmt: skip
            h = (max(zs) - M.Z_TOP_KICAD) if zs else 0.0
        if h >= ENVELOPE_MIN_H:
            out.append((ref, round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2), round(h, 2)))
    return sorted(out)


def board_print_scad(board: str, outline: Path, env: list[tuple]) -> str:
    """Printable board: exact outline and holes (kicad-cli board export) at 1.6 mm, envelopes on top, keep-outs
    engraved 0.4 deep on the controller. Flat on the bed, no supports."""
    s = f"// LC200 RC2 {board} board, test-fit model 1:1: outline + holes from the .kicad_pcb, part envelopes\n"
    s += "difference() {\n union() {\n"
    s += (
        f'  linear_extrude({PCB_T}) projection(cut=true) translate([0, 0, -{M.Z_TOP_KICAD / 2}]) import("{outline}");\n'
    )
    for ref, x0, y0, x1, y1, h in env:
        s += f"  translate([{x0}, {y0}, {PCB_T - 0.01}]) cube([{x1 - x0:.2f}, {y1 - y0:.2f}, {h + 0.01}]);  // {ref}\n"
    s += " }\n"
    if board == "controller":
        for t, (bx, by) in CM.TERMINALS.items():
            x, y = w(bx, by)
            r = 10.5 if t in CM.sys_side_terminals() else 7.0  # layout_rc2_ctrl KEEPOUT_SYS / KEEPOUT_CELL
            s += f"  translate([{x}, {y}, {PCB_T - 0.4}]) difference() {{ cylinder(r={r}, h=1, $fn=96); translate([0,0,-1]) cylinder(r={r - 0.6}, h=3, $fn=96); }}\n"
    label = "RC2 PWR" if board == "power" else "RC2 CTRL"
    s += f'  translate([{W / 2}, 2.5, {PCB_T - 0.4}]) linear_extrude(1) text("{label}", size=2.2, halign="center", valign="center");\n'
    return s + "}\n"


def mockup_stack_scad(power: str, controller: str) -> str:
    """Both printable boards as one test-fit stack on the 4 M3 standoffs (H1..H4), power board flat on the bed.
    Without the board-to-board links (towers, B2B headers/sockets, banana set): those are separate print parts.
    The controller plate spans the 20 mm gap: print with (tree) supports under it."""
    gap = Z_CTRL - Z_PWR - PCB_T
    s = "// LC200 RC2 mock-up stack 1:1: power board + 4 standoffs + controller, without board-to-board links\n"
    s += power
    for bx, by in mount_holes():
        x, y = w(bx, by)
        s += f"translate([{x}, {y}, {PCB_T - 0.01}]) {_hex(STANDOFF_AF, gap + 0.02, 3.2)}\n"
    return s + f"translate([0, 0, {PCB_T + gap}]) {{\n{controller}}}\n"


def _mark(text: str, size: float, x: float, y: float, z: float, mirror: bool = False) -> str:
    m = "mirror([1,0,0]) " if mirror else ""
    return f'translate([{x}, {y}, {z}]) {m}linear_extrude(1) text("{text}", size={size}, halign="center", valign="center");\n'


def print_parts() -> dict:
    """Separate printable parts, each flat on z = 0 and support-free. Name -> OpenSCAD source."""
    gap = Z_CTRL - Z_PWR - PCB_T
    hex_af = 10.0
    p = {}
    s = "// VOORLOPIG: 3x tower dummy, M6 hex 10 AF x 20 (REQ length), bore 6.4: clamp with M6 threaded rod\n"
    for i in range(3):
        s += (
            f"translate([{i * 15}, 0, 0]) difference() {{ {_hex(hex_af, gap, 6.4)} {_mark('V', 3, 0, 0, gap - 0.4)}}}\n"
        )
    p["towers-3x_VOORLOPIG"] = s
    s = "// 4x M3 standoff dummy 5.5 AF x 20, bore 3.2 (ASSUME; a bought M3 x 20 F/F standoff is better)\n"
    for i in range(4):
        s += f"translate([{i * 10}, 0, 0]) {_hex(STANDOFF_AF, gap, 3.2)}\n"
    p["standoffs-4x_ASSUME"] = s
    fx, fy = FIN_ZONE[2] - FIN_ZONE[0], FIN_ZONE[3] - FIN_ZONE[1]
    s = "// VOORLOPIG fin envelope dummy (HW-014 §4): hold it under the power board below Q101/Q102, check the air gap\n"
    s += f"difference() {{ cube([{fx}, {fy}, {FIN_H}]); {_mark('FIN', 3, fx / 2, fy / 2, FIN_H - 0.4)}}}\n"
    p["fin-envelope_VOORLOPIG"] = s
    pitch = CM.BRIDGE_PITCH
    s = "// VOORLOPIG banana set (O-21 not chosen): 3 socket collars, bridge bar with pins (pins up), stacking stem\n"
    for i in range(3):  # collar: through the 13 mm controller hole onto the tower, 5 mm above the board
        s += f"translate([{i * 16}, 0, 0]) difference() {{ cylinder(d={CM.SOCKET_COLLAR_D}, h={PCB_T + 5}, $fn=64); translate([0,0,-1]) cylinder(d=4.2, h=10, $fn=32); }}\n"
    s += f"translate([0, 20, 0]) difference() {{ union() {{ hull() {{ translate([-4.5, -4.5, 0]) cube([9, 9, 6]); translate([-4.5, {pitch - 4.5}, 0]) cube([9, 9, 6]); }}\n"
    s += f"  for (y = [0, {pitch}]) translate([0, y, 6]) cylinder(d=4, h=4, $fn=32); }}\n"
    s += "  translate([0, 0, -1]) cylinder(d=4.2, h=4.5, $fn=32);  // stem socket on the top face (on the bed)\n"
    s += f"  translate([0, {pitch / 2}, -0.01]) rotate(90) {_mark('VOORLOPIG', 2.6, 0, 0, 0, mirror=True).strip()} }}\n"
    s += "translate([20, 20, 0]) { cylinder(d=8, h=22, $fn=48); translate([0,0,22]) cylinder(d=3.8, h=3.4, $fn=32); }  // stem\n"
    p["banana-bridge-set_VOORLOPIG"] = s
    s = "// VOORLOPIG Samtec bodies (HW-012, VERIFY): TSW-1xx-20 bodies (2.54) and BCS-1xx-PE-BE bodies (7.37), holes 1.1\n"
    x = 0.0
    for n in (7, 6):
        for body_w, body_l, h in ((5.08, n * 2.54, S.TSW_BODY), (6.08, n * 2.54 + 1, S.BCS_BODY)):
            s += f"translate([{x}, 0, 0]) difference() {{ cube([{body_w}, {body_l}, {h}]);\n"
            for r in (0, 1):
                for i in range(n):
                    s += f"  translate([{(body_w - 2.54) / 2 + 2.54 * r}, {(body_l - n * 2.54) / 2 + 1.27 + 2.54 * i}, -1]) cylinder(d=1.1, h={h + 2}, $fn=12);\n"
            s += "}\n"
            x += body_w + 4
    p["b2b-bodies_VOORLOPIG"] = s
    s = lid_scad().replace("difference() {", f"translate([0, 0, {-LID_Z}]) difference() {{", 1)
    p["lid_VOORLOPIG"] = s
    return p


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tool_version(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    return (r.stdout or r.stderr).strip().splitlines()[0]


def write_manifest(outputs: dict):
    root = TOOLS.parents[3]
    rel = [str(p.relative_to(root)) for p in SOURCES]
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout
    dirty = subprocess.run(["git", "status", "--porcelain", "--", *rel], cwd=root, capture_output=True, text=True)
    manifest = {
        "revision": "LC200 RC2, placement stage (HW-013 §9/§10), test-fit models, not for production",
        "generated_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_commit": head.strip(),
        "sources_uncommitted_at_generation": bool(dirty.stdout.strip()),
        "tools": {
            "kicad-cli": _tool_version(["kicad-cli", "version"]),
            "openscad": _tool_version(["openscad", "--version"]),
        },  # fmt: skip
        "sources": {r: _sha(p) for r, p in zip(rel, SOURCES, strict=True)},
        "outputs": {str(p.relative_to(OUT)): {"sha256": _sha(p), **info} for p, info in sorted(outputs.items())},
    }
    (OUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts, printables, outputs = {}, {}, {}
        (OUT / "print").mkdir(exist_ok=True)
        for board, pcb in (("power", RC2 / "power" / "lc200_power.kicad_pcb"),
                           ("controller", RC2 / "controller" / "lc200_ctrl.kicad_pcb")):  # fmt: skip
            raw = tmp / f"{board}.stl"
            kicad_board(board, pcb, raw)
            outline = tmp / f"{board}_outline.stl"
            subprocess.run(["kicad-cli", "pcb", "export", "stl", "--drill-origin", "--board-only", "-f",
                            "-o", str(outline), str(pcb)], check=True, capture_output=True)  # fmt: skip
            env = envelopes(board, raw)
            printables[f"print/print_{board}-board"] = board_print_scad(board, outline, env)
            print(f"{board}: {len(env)} envelopes >= {ENVELOPE_MIN_H} mm")
            z = Z_PWR if board == "power" else Z_CTRL
            (tmp / f"{board}.scad").write_text(f'translate([0, 0, {z}]) import("{raw}");\n')
            parts[board] = tmp / f"{board}.scad"
        (tmp / "frame.scad").write_text(f'{pair_to_assembly()} import("{BR.OUT / "lc200-rc2_frame.stl"}");\n')
        parts["frame"] = tmp / "frame.scad"
        sources = {"resistors_REFERENCE": resistors_scad(),
                   "provisional_VOORLOPIG": provisional_scad() + bodies_scad(), "standoffs_ASSUME": standoffs_scad(),
                   "lid_VOORLOPIG": lid_scad(), "cooling-reservation_VOORLOPIG": cooling_reservation_scad(), "placement-jig": jig_scad(), "placement-jig_left": jig_scad(part="left"),
                   "placement-jig_right": jig_scad(part="right"), "10x-envelope": envelopes_scad()}  # fmt: skip
        for name, src in sources.items():
            (tmp / f"{name}.scad").write_text(src)
            parts[name] = tmp / f"{name}.scad"
        printables["print/print_mockup-board-stack"] = mockup_stack_scad(
            printables["print/print_power-board"], printables["print/print_controller-board"]
        )
        asm = [
            "frame",
            "resistors_REFERENCE",
            "power",
            "standoffs_ASSUME",
            "provisional_VOORLOPIG",
            "controller",
            "cooling-reservation_VOORLOPIG",
        ]
        printables.update({f"print/print_{k}": v for k, v in print_parts().items()})
        for name, src in printables.items():
            (tmp / f"{name.split('/')[-1]}.scad").write_text(src)
            parts[name] = tmp / f"{name.split('/')[-1]}.scad"
        (tmp / "assembly.scad").write_text("".join(f"include <{parts[k]}>\n" for k in asm))
        parts["assembly"] = tmp / "assembly.scad"
        for name, scad in parts.items():
            stl = tmp / f"{name.replace('/', '_')}.out.stl"
            M.openscad(scad, stl)
            tris = M.read_stl(stl)
            dest = OUT / (f"{name}.stl" if name.startswith("print/") else f"lc200-rc2_{name}.stl")
            M.write_stl(dest, tris, f"LC200 RC2 {name.split('/')[-1]} 1:1 mm")
            bb = M.bbox(tris)
            outputs[dest] = {"triangles": len(tris), "bbox_mm": [[round(a, 3), round(b, 3)] for a, b in bb]}
            print(f"{name:34s} {len(tris):7d} triangles  bbox {bb}")
        for name in ("provisional_VOORLOPIG", "standoffs_ASSUME", "lid_VOORLOPIG", "placement-jig", "10x-envelope",
                     "resistors_REFERENCE", "cooling-reservation_VOORLOPIG"):  # fmt: skip
            (OUT / f"{name}.scad").write_text(sources[name])  # small parametric sources next to the STLs
            outputs[OUT / f"{name}.scad"] = {}
        for name, src in printables.items():  # board sources import a temporary outline: keep the parts only
            if "board" not in name:
                (OUT / f"{name}.scad").write_text(src)
                outputs[OUT / f"{name}.scad"] = {}
    write_manifest(outputs)


if __name__ == "__main__":
    main()
