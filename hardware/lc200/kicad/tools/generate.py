#!/usr/bin/env python3
"""Generate the LC200 rev. A KiCad project from lc200_design.py.

    python3 hardware/lc200/kicad/tools/generate.py            # symbols, schematic, BOM
    python3 hardware/lc200/kicad/tools/generate.py --pcb      # + preliminary PCB placement (needs KiCad's pcbnew)
    python3 hardware/lc200/kicad/tools/generate.py --rc2      # RC2: power board + controller board (lc200_rc2.py)

Uses the system python3 for --pcb (pcbnew is not on PyPI). The output is a starting point for manual work
in KiCad: schematic connectivity is by net labels, the PCB is placement only (no routing, placeholder outline).
"""

import csv
import math
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lc200_design as D  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
PROJECT = "lc200"
NS = uuid.UUID("6f1d3c52-6a8e-4f1e-9b2a-1c0de00c2000")
G = 2.54
FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) (hide yes))"


def use(design, out: Path, project: str):
    """Point the writers at another design (an object with the lc200_design interface), output dir and project."""
    global D, OUT, PROJECT
    D, OUT, PROJECT = design, Path(out), project


def _title() -> str:
    return getattr(D, "TITLE", "LC200 rev. A")


def uid(*key) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


def q(s: str) -> str:
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


# =========================================================================== symbols
def sym_geometry(name):
    prefix, pins = D.SYMBOLS[name]
    left = [p for p in pins if p[3] == "L"]
    right = [p for p in pins if p[3] == "R"]
    n = max(len(left), len(right), 1)
    two_pin = len(pins) <= 2 and all(p[1] == p[0] or len(p[1]) <= 3 for p in pins) and name not in ("Conn2",)
    lw = max([len(p[1]) for p in left] or [0])
    rw = max([len(p[1]) for p in right] or [0])
    if two_pin or name in ("Banana", "Wire", "TestPoint", "BAT54S"):
        w = 5.08
    else:
        w = math.ceil(((lw + rw) * 0.9 + 3) / G) * G
    top = math.ceil((n - 1) / 2) * G
    h = top * 2 + G
    pos = {}
    for side, lst in (("L", left), ("R", right)):
        for i, p in enumerate(lst):
            x = -(w / 2 + G) if side == "L" else (w / 2 + G)
            pos[p[0]] = (round(x, 3), round(top - i * G, 3), 0 if side == "L" else 180)
    return prefix, pins, w, h, top, pos, two_pin


def symbol_def(name, libname=None):
    prefix, pins, w, h, top, pos, two_pin = sym_geometry(name)
    full = f"{libname}:{name}" if libname else name
    is_flag = name == "PWR_FLAG"
    lines = [f"(symbol {q(full)}"]
    if is_flag:
        lines.append("(power)")
    if two_pin or name in ("Banana", "Wire", "TestPoint"):
        lines.append("(pin_numbers (hide yes)) (pin_names (offset 0.254) (hide yes))")
    else:
        lines.append("(pin_names (offset 0.508))")
    lines.append(f"(exclude_from_sim no) (in_bom {'no' if is_flag else 'yes'}) (on_board {'no' if is_flag else 'yes'})")
    lines.append(f'(property "Reference" {q(prefix)} (at 0 {top + G * 1.5:.2f} 0) {FONT})')
    lines.append(f'(property "Value" {q(name)} (at 0 {-(top + G * 1.5):.2f} 0) {FONT})')
    lines.append(f'(property "Footprint" "" (at 0 0 0) {HIDE})')
    lines.append(f'(property "Datasheet" "" (at 0 0 0) {HIDE})')
    lines.append(
        f"(symbol {q(name + '_0_1')} (rectangle (start {-w / 2:.2f} {top + G / 2:.2f}) "
        f"(end {w / 2:.2f} {-(top + G / 2):.2f}) (stroke (width 0.254) (type default)) "
        f"(fill (type {'none' if two_pin else 'background'}))))"
    )
    plines = []
    for num, pname, etype, _side in pins:
        x, y, a = pos[num]
        plines.append(
            f"(pin {etype} line (at {x} {y} {a}) (length {G}) (name {q(pname)} {FONT}) (number {q(num)} {FONT}))"
        )
    lines.append(f"(symbol {q(name + '_1_1')} " + " ".join(plines) + ")")
    lines.append(")")
    return "\n".join(lines)


def write_symbol_lib():
    body = "\n".join(symbol_def(n) for n in D.SYMBOLS)
    (OUT / f"{PROJECT}.kicad_sym").write_text(
        f'(kicad_symbol_lib (version 20231120) (generator "lc200_gen") (generator_version "1.0")\n{body}\n)\n'
    )


# =========================================================================== footprints (project-local)
def write_footprints():
    pretty = OUT / f"{PROJECT}.pretty"
    pretty.mkdir(exist_ok=True)
    # Isabellenhuette BVS 3920, pad layout from the datasheet (issue 24-Jan-2025): pads a=2.7 x w=6.2 mm, gap x=5.6 mm.
    # Kelvin sense pads 3/4 sit on the inner edge of the power pads (manufacturer Kelvin layout),
    # tied by net-tie groups.
    cx = 5.6 / 2 + 2.7 / 2
    (
        pretty / "R_Shunt_Isabellenhuette_BVS_3920_Kelvin.kicad_mod"
    ).write_text(f"""(footprint "R_Shunt_Isabellenhuette_BVS_3920_Kelvin"
 (version 20240108) (generator "lc200_gen") (layer "F.Cu")
 (descr "Isabellenhuette BVS 3920 shunt, datasheet pcb-layout proposal, Kelvin taps on inner pad edges")
 (attr smd) (net_tie_pad_groups "1,3" "2,4")
 (property "Reference" "REF**" (at 0 -4.6 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "BVS-M-R0005" (at 0 4.6 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (fp_rect (start -5 -2.6) (end 5 2.6) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start -5.9 -3.5) (end 5.9 3.5) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
 (pad "1" smd rect (at {-cx:.3f} 0) (size 2.7 6.2) (layers "F.Cu" "F.Paste" "F.Mask"))
 (pad "2" smd rect (at {cx:.3f} 0) (size 2.7 6.2) (layers "F.Cu" "F.Paste" "F.Mask"))
 (pad "3" smd rect (at {-(5.6 / 2 + 0.25):.3f} 0) (size 0.5 0.5) (layers "F.Cu"))
 (pad "4" smd rect (at {5.6 / 2 + 0.25:.3f} 0) (size 0.5 0.5) (layers "F.Cu"))
)
""")
    # Resistor wire pad (Vincent 13-12-2026): 2.5 mm2 copper soldered directly; finished hole 2.5 mm, pad 6 mm
    (pretty / "SolderWire_2.5sqmm_D2.5mm_Pad6mm.kicad_mod").write_text("""(footprint "SolderWire_2.5sqmm_D2.5mm_Pad6mm"
 (version 20240108) (generator "lc200_gen") (layer "F.Cu")
 (descr "Direct solder pad for a 2.5 mm2 wire, plated hole 2.5 mm finished, pad 6 mm")
 (attr through_hole)
 (property "Reference" "REF**" (at 0 -4.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "WIRE" (at 0 4.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (fp_circle (center 0 0) (end 3.5 0) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_circle (center 0 0) (end 3.5 0) (stroke (width 0.05) (type default)) (fill none) (layer "B.CrtYd"))
 (pad "1" thru_hole circle (at 0 0) (size 6 6) (drill 2.5) (layers "*.Cu" "*.Mask"))
)
""")
    # SIP-4 isolated DC/DC, YLPTEC B_S-1WR3 drawing: 11.5 x 6.0 mm body, pitch 2.54, hole 1.0 mm recommended.
    (pretty / "DCDC_SIP4_P2.54mm.kicad_mod").write_text("""(footprint "DCDC_SIP4_P2.54mm"
 (version 20240108) (generator "lc200_gen") (layer "F.Cu")
 (descr "SIP-4 1 W isolated DC/DC (B_S-1WR3), body 11.5 x 6.0 mm, pin 1 = -Vin; body offset VERIFY on part")
 (attr through_hole)
 (property "Reference" "REF**" (at 3.81 -4.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "B2412S-1WR3" (at 3.81 4.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (fp_rect (start -1.94 -3.0) (end 9.56 3.0) (stroke (width 0.12) (type default)) (fill none) (layer "F.SilkS"))
 (fp_rect (start -2.2 -3.3) (end 9.8 3.3) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
 (pad "1" thru_hole rect (at 0 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask"))
 (pad "2" thru_hole circle (at 2.54 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask"))
 (pad "3" thru_hole circle (at 5.08 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask"))
 (pad "4" thru_hole circle (at 7.62 0) (size 1.8 1.8) (drill 1.0) (layers "*.Cu" "*.Mask"))
)
""")
    if PROJECT != "lc200":  # RC2 only; RC1 keeps its M6 pads
        # HW-013 tower foot: brass M6 hex standoff 10 AF (corner r 5.77) on a 11 mm pad; M6 bolt from below
        (pretty / "Tower_M6_Pad11.kicad_mod").write_text("""(footprint "Tower_M6_Pad11"
 (version 20240108) (generator "lc200_gen") (layer "F.Cu")
 (descr "HW-013 power tower: M6 hex standoff 10 AF on top, M6 bolt from below; plated hole 6.4, pad 11 mm")
 (attr through_hole)
 (property "Reference" "REF**" (at 0 -6.8 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "TOWER" (at 0 6.8 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (fp_circle (center 0 0) (end 5.9 0) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_circle (center 0 0) (end 5.9 0) (stroke (width 0.05) (type default)) (fill none) (layer "B.CrtYd"))
 (pad "1" thru_hole circle (at 0 0) (size 11 11) (drill 6.4) (layers "*.Cu" "*.Mask"))
)
""")
    if any(p.footprint == "lc200:SATA_Power_15P_Male_Horizontal" for p in D.PARTS):
        _write_sata_placeholder(pretty)


def _write_sata_placeholder(pretty):
    """RC2 J303 (HW-010 §2a, HW-016 F-2): Hanbo SATA-019M-15PS1BY (LCSC C56202643), SATA power 15P male, right angle,
    through-hole, from its drawing (rev A4, "recommend PCB layout"): 15 contacts at 1.27, board-lock pegs D1.60 at
    25.40, 0.15 behind the contact row; body 29.40 wide, front 8.25 ahead of the contacts, ears to 2.79 behind.
    Origin = centre of the contact row, +y = towards the back. P1 at +x: the power-segment key end (KiCad 3D model of
    SATA_Amphenol_10029364, P1 next to the key; key on the left of the Hanbo front view). Contact hole 0.75 instead of
    the drawing's 0.80 (+-0.05) for a 0.16 ring at 1.27 pitch: pin 0.45 x 0.25 (diagonal 0.51) VERIFY on the part."""
    pads = "".join(
        f' (pad "P{i}" thru_hole circle (at {(8 - i) * 1.27:.3f} 0) (size 1.07 1.07) (drill 0.75)'
        ' (layers "*.Cu" "*.Mask") (clearance 0.2))\n'
        for i in range(1, 16)
    )
    pegs = "".join(
        f' (pad "MP" thru_hole circle (at {x:.2f} 0.15) (size 2.2 2.2) (drill 1.6) (layers "*.Cu" "*.Mask"))\n'
        for x in (-12.70, 12.70)
    )
    (pretty / "SATA_Power_15P_Male_Horizontal.kicad_mod").write_text(f"""(footprint "SATA_Power_15P_Male_Horizontal"
 (version 20240108) (generator "lc200_gen") (layer "F.Cu")
 (descr "SATA power 15P male, right angle, THT: Hanbo SATA-019M-15PS1BY (C56202643) drawing rev A4; front 8.25 ahead")
 (attr through_hole)
 (property "Reference" "REF**" (at 0 4.2 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "SATA_PWR" (at 0 -4.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (fp_rect (start -14.7 -8.25) (end 14.7 -0.86) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start -14.7 -0.86) (end -11.4 2.79) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
 (fp_rect (start 11.4 -0.86) (end 14.7 2.79) (stroke (width 0.1) (type default)) (fill none) (layer "F.Fab"))
 (fp_text user "MATING FACE" (at 0 -7.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
 (fp_circle (center 8.89 1.5) (end 9.19 1.5) (stroke (width 0.15) (type default)) (fill solid) (layer "F.SilkS"))
 (fp_rect (start -14.7 -8.5) (end 14.7 2.79) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))
{pads}{pegs})
""")


# =========================================================================== schematic
ROOT = uid("root")


def sheet_uuid(s):
    return uid("sheet", s)


def label_len(text):
    return len(text) * 1.1 + 4.0


def place_sheet(sheet, parts, flags):
    """Return (symbols, wires, labels, noconnects) S-expressions for one sheet."""
    nsheets = D.net_sheets()
    items = []
    x0, y0, xmax = 25.4, 30.48, 380.0
    x, y, row_h = x0, y0, 0.0
    for p in parts + flags:
        name = p.symbol
        _prefix, pins, w, h, top, pos, _ = sym_geometry(name)
        lnets = [p.pins.get(pp[0]) for pp in pins if pp[3] == "L"]
        rnets = [p.pins.get(pp[0]) for pp in pins if pp[3] == "R"]
        lw = max([label_len(n) for n in lnets if n] or [0])
        rw = max([label_len(n) for n in rnets if n] or [0])
        block_w = lw + w + rw + 4 * G + 5.08
        block_h = h + 4 * G
        if x + block_w > xmax:
            x, y, row_h = x0, y + row_h, 0.0
        sx = round((x + lw + 2 * G + w / 2) / G) * G
        sy = round((y + top + 2 * G) / G) * G
        items.append(symbol_instance(p, sheet, sx, sy, top))
        for num, _pname, _etype, side in pins:
            px, py, _a = pos[num]
            ax, ay = sx + px, sy - py
            net = p.pins.get(num)
            if net is None:
                items.append(f"(no_connect (at {ax:.2f} {ay:.2f}) (uuid {q(uid(p.ref, num, 'nc'))}))")
                continue
            ex = ax - G if side == "L" else ax + G
            items.append(
                f"(wire (pts (xy {ax:.2f} {ay:.2f}) (xy {ex:.2f} {ay:.2f})) (stroke (width 0) (type default)) "
                f"(uuid {q(uid(p.ref, num, 'w'))}))"
            )
            angle = 180 if side == "L" else 0
            just = "right" if side == "L" else "left"
            if len(nsheets.get(net, ())) > 1:
                items.append(
                    f"(global_label {q(net)} (shape passive) (at {ex:.2f} {ay:.2f} {angle}) "
                    f"(effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid(p.ref, num, 'l'))}))"
                )
            else:
                items.append(
                    f"(label {q(net)} (at {ex:.2f} {ay:.2f} {angle}) "
                    f"(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(uid(p.ref, num, 'l'))}))"
                )
        x += block_w
        row_h = max(row_h, block_h)
    return items


def symbol_instance(p, sheet, sx, sy, top):
    path = f"/{ROOT}/{sheet_uuid(sheet)}" if sheet != "root" else f"/{ROOT}"
    is_flag = p.symbol == "PWR_FLAG"
    in_bom = "no" if (is_flag or p.symbol in ("TestPoint", "NetTie_2", "Jumper")) else "yes"
    props = [
        ("Reference", p.ref, False, top + G * 1.5),
        ("Value", p.value, False, -(top + G * 1.5)),
        ("Footprint", p.footprint, True, 0),
        ("Datasheet", "", True, 0),
        ("LCSC", p.lcsc, True, 0),
        ("MPN", p.mpn, True, 0),
        ("Status", p.status, True, 0),
        ("Note", p.note, True, 0),
    ]
    out = [
        f"(symbol (lib_id {q('lc200:' + p.symbol)}) (at {sx:.2f} {sy:.2f} 0) (unit 1) (exclude_from_sim no) "
        f"(in_bom {in_bom}) (on_board {'no' if is_flag else 'yes'}) (dnp {'yes' if p.dnp else 'no'}) "
        f"(uuid {q(uid('sym', p.ref))})"
    ]
    for k, v, hide, dy in props:
        out.append(f"(property {q(k)} {q(v)} (at {sx:.2f} {sy - dy:.2f} 0) {HIDE if hide else FONT})")
    for num in D.SYMBOLS[p.symbol][1]:
        out.append(f"(pin {q(num[0])} (uuid {q(uid('pin', p.ref, num[0]))}))")
    out.append(f"(instances (project {q(PROJECT)} (path {q(path)} (reference {q(p.ref)}) (unit 1))))")
    out.append(")")
    return "\n".join(out)


def lib_symbols(names):
    return "(lib_symbols\n" + "\n".join(symbol_def(n, "lc200") for n in sorted(names)) + "\n)"


def flags_needed():
    """One PWR_FLAG on every net that has a power input but no power output (ERC driver)."""
    types = {}
    for p in D.PARTS:
        for num, _pname, etype, _ in D.SYMBOLS[p.symbol][1]:
            net = p.pins.get(num)
            if net:
                types.setdefault(net, set()).add(etype)
    nets = sorted(n for n, t in types.items() if "power_in" in t and "power_out" not in t)
    first_sheet = {}
    for p in D.PARTS:
        for net in p.pins.values():
            if net and net not in first_sheet:
                first_sheet[net] = p.sheet
    return [
        D.Part(f"#FLG{i + 1:02d}", "PWR_FLAG", "PWR_FLAG", "", {"1": n}, first_sheet[n], status="DS")
        for i, n in enumerate(nets)
    ]


def header(title, page_comment):
    return (
        f'(kicad_sch (version 20231120) (generator "lc200_gen") (generator_version "1.0")\n'
        f'(uuid {q(ROOT if page_comment == "root" else uid("file", page_comment))})\n(paper "A3")\n'
        f'(title_block (title {q(title)}) (date "2026-12-12") (rev "A") (company "eMeSiX")\n'
        f' (comment 1 "LC200 universal isolated AC/DC switch - generated from tools/lc200_design.py")\n'
        f' (comment 2 "Ground nets per ADR-0002, no generic GND. Status per part: DS / LISTING / OPEN"))\n'
    )


def write_schematic():
    flags = flags_needed()
    for sheet, title in D.SHEETS.items():
        parts = [p for p in D.PARTS if p.sheet == sheet]
        fl = [f for f in flags if f.sheet == sheet]
        names = {p.symbol for p in parts + fl}
        body = place_sheet(sheet, parts, fl)
        (OUT / f"{sheet}.kicad_sch").write_text(
            header(f"{_title()} - {title}", sheet) + lib_symbols(names) + "\n" + "\n".join(body) + "\n)\n"
        )
    # root
    rows = []
    for i, (sheet, title) in enumerate(D.SHEETS.items()):
        sx, sy = 30 + (i % 3) * 120, 40 + (i // 3) * 70
        rows.append(
            f"(sheet (at {sx} {sy}) (size 100 45) (fields_autoplaced yes) (stroke (width 0.1524) (type solid)) "
            f"(fill (color 0 0 0 0.0000)) (uuid {q(sheet_uuid(sheet))})\n"
            f' (property "Sheetname" {q(title)} (at {sx} {sy - 0.7} 0) '
            f"(effects (font (size 1.27 1.27)) (justify left bottom)))\n"
            f' (property "Sheetfile" {q(sheet + ".kicad_sch")} (at {sx} {sy + 45.6} 0) '
            f"(effects (font (size 1.27 1.27)) (justify left top)))\n"
            f" (instances (project {q(PROJECT)} (path {q('/' + ROOT)} (page {q(str(i + 2))})))))"
        )
    notes = getattr(D, "NOTES", None) or (
        "LC200 rev. A - universele geisoleerde AC/DC-schakelprint (ADR-0009).\\n"
        "Bladen apart reviewbaar: vermogen, meetketen, hardwarebeveiliging,\\n"
        "geisoleerde voeding, communicatie, controller.\\n"
        "Barriere SYS_GND <-> cel: alleen U301 (CA-IS3742LN) en PS401 (B2412S).\\n"
        "Contour, montagegaten en buspositie na 3D-scan.\\n"
        "Nog geen productieorder; eerst 2 prototypes."
    )
    rows.append(
        f"(text {q(notes)} (exclude_from_sim no) (at 30 190 0) (effects (font (size 2 2)) (justify left bottom)) "
        f"(uuid {q(uid('rootnote'))}))"
    )
    (OUT / f"{PROJECT}.kicad_sch").write_text(
        header(f"{_title()} - overzicht", "root")
        + "(lib_symbols)\n"
        + "\n".join(rows)
        + '\n(sheet_instances (path "/" (page "1")))\n)\n'
    )


def write_project_files():
    (OUT / "sym-lib-table").write_text(
        '(sym_lib_table (version 7)\n  (lib (name "lc200")(type "KiCad")(uri "${KIPRJMOD}/'
        + PROJECT
        + '.kicad_sym")(options "")(descr "LC200 project symbols"))\n)\n'
    )
    (OUT / "fp-lib-table").write_text(
        '(fp_lib_table (version 7)\n  (lib (name "lc200")(type "KiCad")(uri "${KIPRJMOD}/'
        + PROJECT
        + '.pretty")(options "")(descr "LC200 project footprints"))\n)\n'
    )
    pro = OUT / f"{PROJECT}.kicad_pro"
    if not pro.exists():
        pro.write_text('{\n  "meta": {"filename": "' + PROJECT + '.kicad_pro", "version": 1},\n  "sheets": []\n}\n')


# =========================================================================== BOM
def write_bom():
    groups = {}
    for p in D.PARTS:
        if p.symbol in ("TestPoint", "NetTie_2", "Jumper"):
            continue
        asm = "DNP" if p.dnp else p.extra.get("assembly", "JLCPCB" if p.lcsc else "OPEN")
        key = (p.value, p.footprint, p.lcsc, p.mpn, p.status, p.dnp, asm)
        groups.setdefault(key, []).append(p.ref)
    rows = sorted(groups.items(), key=lambda kv: kv[1][0])
    with open(OUT / "bom" / f"{PROJECT}_bom_jlcpcb.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (value, fp, lcsc, mpn, _status, _dnp, asm), refs in rows:
            if asm != "JLCPCB":
                continue
            w.writerow([mpn or value, ",".join(refs), fp.split(":")[-1], lcsc])
    with open(OUT / "bom" / f"{PROJECT}_bom_full.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Qty", "Value", "MPN", "LCSC", "Footprint", "Status", "DNP", "Assembly"])
        for (value, fp, lcsc, mpn, status, dnp, asm), refs in rows:
            w.writerow([",".join(refs), len(refs), value, mpn, lcsc, fp, status, "DNP" if dnp else "", asm])


# =========================================================================== PCB (pcbnew)
BOARD_W = 45.0  # width of the resistor pair (O-08); length follows from the placement, contour after the 3D scan


def zone_of(p):
    sys_only = all((n is None) or (n in D.SYS_NETS) for n in p.pins.values())
    if p.ref in D.BARRIER_PARTS:
        return "barrier"
    if p.ref in ("J101", "J102", "F101", "J103", "J105"):
        return "top"
    if p.ref in ("J104", "J106"):
        return "bottom"
    if sys_only:
        return "sys"
    if p.sheet == "power":
        return "pwr"
    return "iso"


ZONE_ORDER = ("top", "sys", "barrier", "iso", "pwr", "bottom")
BOARD_INNER_W = 43.4  # usable width inside a 0.8 mm edge margin
ZONE_GAP = 1.5  # spacing between zones; the SYS zone gets the isolation gap on both sides


def write_pcb():
    import pcbnew

    board = pcbnew.NewBoard(str(OUT / f"{PROJECT}.kicad_pcb"))
    # JLCPCB standard capability is 0.1 mm track/space; 0.15 mm keeps margin and allows 0.5 mm-pitch VSSOP
    board.GetDesignSettings().m_NetSettings.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.15))
    netinfo = {}
    for name in sorted(D.nets()):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    libroot = Path("/usr/share/kicad/footprints")
    placed, bottom = [], []
    loaded = []
    for p in D.PARTS:
        lib, name = p.footprint.split(":")
        path = OUT / f"{PROJECT}.pretty" if lib == "lc200" else libroot / f"{lib}.pretty"
        fp = pcbnew.FootprintLoad(str(path), name)
        if fp is None:
            raise SystemExit(f"footprint not found: {p.footprint}")
        fp.SetReference(p.ref)
        fp.SetValue(p.value)
        fp.SetFPIDAsString(p.footprint)
        fp.SetPath(pcbnew.KIID_PATH(f"/{sheet_uuid(p.sheet)}/{uid('sym', p.ref)}"))
        if p.dnp:
            fp.SetDNP(True)
        for pad in fp.Pads():
            net = p.pins.get(pad.GetNumber())
            if net:
                pad.SetNet(netinfo[net])
        board.Add(fp)
        loaded.append((p, fp))

    def size(fp):
        crt = fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd)
        bb = crt.BBox() if not crt.IsEmpty() else fp.GetBoundingBox()
        return bb, pcbnew.ToMM(bb.GetWidth()) + 0.3, pcbnew.ToMM(bb.GetHeight()) + 0.3

    def small(p, fp):  # may go to the bottom side: SMD passives, net ties, test points
        return bool(fp.GetAttributes() & pcbnew.FP_SMD) and p.symbol in ("R", "C", "NetTie_2", "TestPoint", "Ferrite")

    def split(free, x, y, w, h):
        new = []
        for fx, fy, fw, fh in free:
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                new.append((fx, fy, fw, fh))
                continue
            if x > fx:
                new.append((fx, fy, x - fx, fh))
            if x + w < fx + fw:
                new.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy:
                new.append((fx, fy, fw, y - fy))
            if y + h < fy + fh:
                new.append((fx, y + h, fw, fy + fh - y - h))
        return [
            r
            for r in new
            if not any(
                r != o and r[0] >= o[0] and r[1] >= o[1] and r[0] + r[2] <= o[0] + o[2] and r[1] + r[3] <= o[1] + o[3]
                for o in new
            )
        ]

    def maxrects(items, height, blocked=()):
        """MaxRects in a BOARD_INNER_W x height bin with pre-blocked rectangles; returns ({ref: (x, y, rot)}, rest)."""
        free = [(0.0, 0.0, BOARD_INNER_W, height)]
        for b in blocked:
            free = split(free, *b)
        pos, rest = {}, []
        for p, fp in items:
            _, w0, h0 = size(fp)
            best = None
            for rot, (w, h) in ((0, (w0, h0)), (90, (h0, w0))):
                for fx, fy, fw, fh in free:
                    if w <= fw + 1e-9 and h <= fh + 1e-9:
                        score = (fy + h, min(fw - w, fh - h), fx, rot)
                        if best is None or score < best[0]:
                            best = (score, fx, fy, rot, w, h)
            if best is None:
                rest.append((p, fp))
                continue
            _, x, y, rot, w, h = best
            pos[p.ref] = (x, y, rot)
            free = split(free, x, y, w, h)
        return pos, rest

    def put(items, pos, y0):
        for p, fp in items:
            if p.ref in pos:
                x, y, rot = pos[p.ref]
                fp.SetOrientationDegrees(rot)
                bb, _, _ = size(fp)
                off_x = pcbnew.ToMM(fp.GetPosition().x - bb.GetX())
                off_y = pcbnew.ToMM(fp.GetPosition().y - bb.GetY())
                fp.SetPosition(pcbnew.VECTOR2I_MM(0.8 + x + off_x + 0.15, y0 + y + off_y + 0.15))

    def area(items):
        return sum(size(fp)[1] * size(fp)[2] for _, fp in items)

    y, zone_y = 0.5, {}
    for z in ZONE_ORDER:
        members = sorted((pf for pf in loaded if zone_of(pf[0]) == z), key=lambda pf: -size(pf[1])[1] * size(pf[1])[2])
        big = [pf for pf in members if not small(*pf)]
        little = [pf for pf in members if small(*pf)]
        h = max(3.0, max([min(size(fp)[1:]) for _, fp in big] or [0]), area(big) / BOARD_INNER_W)
        while True:  # smallest height where the big parts fit on top and the small ones fit top + bottom
            pos_top, rest = maxrects(big, h)
            if not rest:
                pos_all, rest_all = maxrects(big + little, h)
                if not rest_all:
                    pos_top, flip, pos_bot = pos_all, [], {}
                    break
                spill = [pf for pf in little if pf[0].ref not in pos_all]
                keep = [pf for pf in little if pf[0].ref in pos_all]
                pos_top, rest2 = maxrects(big + keep, h)
                tht = []  # through-hole parts occupy the bottom side too
                for pp, ff in big:
                    if pp.ref in pos_top and not ff.GetAttributes() & pcbnew.FP_SMD:
                        x, yy, rot = pos_top[pp.ref]
                        _, w, hh = size(ff)
                        tht.append((x, yy, *((hh, w) if rot else (w, hh))))
                pos_bot, rest3 = maxrects(spill, h, tht)
                if not rest2 and not rest3:
                    flip = spill
                    break
            h += 0.5
        top_items = big + [pf for pf in little if pf not in flip]
        put(top_items, pos_top, y)
        placed += [p.ref for p, _ in top_items]
        for _, fp in flip:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        put(flip, pos_bot, y)
        bottom += [p.ref for p, _ in flip]
        zone_y[z] = (y, y + h)
        y += h + ZONE_GAP
    board_h = math.ceil(y)
    # outline
    pts = [(0, 0), (BOARD_W, 0), (BOARD_W, board_h), (0, board_h)]
    for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I_MM(*a))
        seg.SetEnd(pcbnew.VECTOR2I_MM(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)
    # isolation barrier marking (functional, SYS_GND <-> cell)
    for yy in (
        zone_y["sys"][0] - ZONE_GAP / 2,
        zone_y["barrier"][0] + (zone_y["barrier"][1] - zone_y["barrier"][0]) / 2,
    ):
        a, b = (0.0, yy), (BOARD_W, yy)
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I_MM(*a))
        seg.SetEnd(pcbnew.VECTOR2I_MM(*b))
        seg.SetLayer(pcbnew.Cmts_User)
        seg.SetWidth(pcbnew.FromMM(0.3))
        board.Add(seg)
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText(f"PLACEHOLDER OUTLINE 45x{board_h} - contour/holes/bus positions after 3D scan (rev A, preliminary)")
    txt.SetLayer(pcbnew.Cmts_User)
    txt.SetPosition(pcbnew.VECTOR2I_MM(0, -2))
    txt.SetTextSize(pcbnew.VECTOR2I_MM(1, 1))
    board.Add(txt)
    board.Save(str(OUT / f"{PROJECT}.kicad_pcb"))
    print(
        f"pcb: {len(placed)} top, {len(bottom)} bottom; required outline 45 x {board_h} mm; zones "
        + ", ".join(f"{z} {a:.1f}-{b:.1f}" for z, (a, b) in zone_y.items())
    )


def build():
    (OUT / "bom").mkdir(parents=True, exist_ok=True)
    write_symbol_lib()
    write_footprints()
    write_schematic()
    write_project_files()
    write_bom()
    print(f"schematic: {len(D.PARTS)} parts, {len(D.nets())} nets, {len(flags_needed())} PWR_FLAGs")


def main():
    if "--rc2" in sys.argv:
        import lc200_rc2

        for board, out, project in lc200_rc2.projects():
            use(board, out, project)
            build()
        return
    build()
    if "--pcb" in sys.argv:
        write_pcb()


if __name__ == "__main__":
    main()
