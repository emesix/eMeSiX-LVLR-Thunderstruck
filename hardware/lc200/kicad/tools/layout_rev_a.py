#!/usr/bin/env python3
"""LC200 rev. A prototype placement (system python, needs pcbnew).

Replaces the MaxRects space study of generate.py --pcb. Geometry decisions (HW-002 §6, 13-12-2026):
- single-sided SMT assembly; only the leaded NTCs (J201/J202) sit on the bottom (hand-fitted)
- SYS domain at the top end, 4 mm barrier (= CA-IS3742LN creepage), PWR_A island, isolated domain over the
  resistor body, power stage at the RES_LO end
- the resistor pair (measured by Vincent 13-12-2026) is drawn on User.1 in its PROPOSED position

Usage: python3 hardware/lc200/kicad/tools/layout_rev_a.py   (writes lc200.kicad_pcb, unrouted)
"""

import math
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
import lc200_design as D  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
LIBROOT = Path("/usr/share/kicad/footprints")

from rev_a_geometry import (  # noqa: E402
    BARRIER_GAP,
    BARRIER_Y,
    EDGE,
    HOLES,
    ISLAND,
    NTC_Y,
    PAIR_X0,
    PAIR_Y_BODY_TOP,
    POWER_RECTS,
    PS401_X,
    RES_CENTRES_X,
    XS,
    YQ,
    L,
    W,
)


def board_new():
    board = pcbnew.NewBoard(str(OUT / "lc200.kicad_pcb"))
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)  # ground planes only: the router must not cut them
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(pcbnew.FromMM(0.15))
    nc.SetTrackWidth(pcbnew.FromMM(0.2))
    nc.SetViaDiameter(pcbnew.FromMM(0.6))
    nc.SetViaDrill(pcbnew.FromMM(0.3))
    ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
    ds.m_ViasMinSize = pcbnew.FromMM(0.5)
    ds.m_TrackMinWidth = pcbnew.FromMM(
        0.1
    )  # freerouting neck-downs at fine-pitch pads; JLCPCB multilayer min 0.09 (VERIFY at order)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)
    return board


def schematic_net_names():
    """Short design net name -> full schematic net name (nets local to one sheet carry the sheet path)."""
    import subprocess
    import tempfile

    from check_netlist import parse

    with tempfile.TemporaryDirectory() as tmp:
        net = Path(tmp) / "lc200.net"
        subprocess.run(
            [
                "kicad-cli",
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadsexpr",
                "-o",
                str(net),
                str(OUT / "lc200.kicad_sch"),
            ],
            check=True,
            capture_output=True,
        )
        tree = parse(net.read_text())
    nets_node = next(x for x in tree if isinstance(x, list) and x and x[0] == "nets")
    out = {}
    for n in nets_node[1:]:
        full = next(x[1] for x in n if isinstance(x, list) and x[0] == "name")
        out[full.split("/")[-1]] = full
    return out


def unconnected_net(full, ref, num):
    """Schematic name of a no-connect pin's private net, e.g. unconnected-(U401-EN-Pad3)."""
    return next((n for n in full.values() if n.startswith(f"unconnected-({ref}-") and n.endswith(f"-Pad{num})")), None)


def load_parts(board):
    from generate import sheet_uuid, uid  # same KIID paths as the schematic

    full = schematic_net_names()
    nets = {}
    for name in sorted(D.nets()):
        ni = pcbnew.NETINFO_ITEM(board, full[name])
        board.Add(ni)
        nets[name] = ni
    fps = {}
    for p in D.PARTS:
        lib, name = p.footprint.split(":")
        path = OUT / "lc200.pretty" if lib == "lc200" else LIBROOT / f"{lib}.pretty"
        fp = pcbnew.FootprintLoad(str(path), name)
        if fp is None:
            raise SystemExit(f"footprint not found: {p.footprint}")
        fp.SetReference(p.ref)
        fp.SetValue(p.value)
        fp.SetFPIDAsString(p.footprint)
        fp.SetPath(pcbnew.KIID_PATH(f"/{sheet_uuid(p.sheet)}/{uid('sym', p.ref)}"))
        fp.SetDNP(p.dnp)
        for k, v in (("Datasheet", ""), ("LCSC", p.lcsc), ("MPN", p.mpn), ("Status", p.status), ("Note", p.note)):
            fp.SetField(k, v)
            fld = fp.GetField(k)
            if fld:
                fld.SetVisible(False)
                fld.SetLayer(pcbnew.F_Fab)
        fp.SetExcludedFromBOM(p.symbol in ("TestPoint", "NetTie_2", "Jumper"))
        fp.SetExcludedFromPosFiles(p.extra.get("assembly") == "hand" or p.dnp or not p.lcsc)
        fp.Reference().SetLayer(pcbnew.F_Fab)  # designators on the assembly drawing; silkscreen stays clean
        fp.Reference().SetTextSize(pcbnew.VECTOR2I_MM(0.5, 0.5))
        fp.Reference().SetTextThickness(pcbnew.FromMM(0.08))
        for pad in fp.Pads():
            net = p.pins.get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
            elif pad.GetNumber() and (nc := unconnected_net(full, p.ref, pad.GetNumber())):
                if nc not in nets:
                    nets[nc] = pcbnew.NETINFO_ITEM(board, nc)
                    board.Add(nets[nc])
                pad.SetNet(nets[nc])
        board.Add(fp)
        fps[p.ref] = fp
    return fps, nets


# ---------------------------------------------------------------- placement helpers
def crt_box(fp):
    layer = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    c = fp.GetCourtyard(layer)
    bb = c.BBox() if not c.IsEmpty() else fp.GetBoundingBox(False)
    return (
        pcbnew.ToMM(bb.GetLeft()),
        pcbnew.ToMM(bb.GetTop()),
        pcbnew.ToMM(bb.GetRight()),
        pcbnew.ToMM(bb.GetBottom()),
    )


def at(fp, x, y, rot=0, bottom=False):
    if bottom and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))


def pad_xy(fp, num):
    pad = next(p for p in fp.Pads() if p.GetNumber() == num)
    return pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)


class Packer:
    """Nearest-free-spot placement on a 0.25 mm grid inside domain rectangles, courtyards + margin never overlap."""

    def __init__(self, margin=0.2):
        self.boxes = {False: [], True: []}  # per side
        self.margin = margin

    def block(self, box, bottom=False):
        self.boxes[bottom].append(box)

    def add_fixed(self, fp):
        box = crt_box(fp)
        self.boxes[False].append(box)
        if not (fp.GetAttributes() & pcbnew.FP_SMD):  # through-hole parts occupy both sides
            self.boxes[True].append(box)

    def free(self, box, regions, bottom=False):
        m = self.margin
        if not any(r[0] <= box[0] and r[1] <= box[1] and box[2] <= r[2] and box[3] <= r[3] for r in regions):
            return False
        return all(
            box[2] + m <= b[0] or b[2] + m <= box[0] or box[3] + m <= b[1] or b[3] + m <= box[1]
            for b in self.boxes[bottom]
        )

    def place(self, fp, target, regions, rots=(0, 90, 180, 270), step=0.25, rmax=40.0):
        tx, ty = target
        shapes = []
        for rot in rots:
            at(fp, 0, 0, rot)
            x0, y0, x1, y1 = crt_box(fp)
            shapes.append((rot, x0, y0, x1, y1))
        best = None
        n = int(rmax / step)
        for ring in range(n):
            r = ring * step
            if best is not None and r > best[0] + step:
                break
            pts = (
                [(0.0, 0.0)]
                if ring == 0
                else [(dx * step, -r) for dx in range(-ring, ring + 1)]
                + [(dx * step, r) for dx in range(-ring, ring + 1)]
                + [(-r, dy * step) for dy in range(-ring + 1, ring)]
                + [(r, dy * step) for dy in range(-ring + 1, ring)]
            )
            for dx, dy in pts:
                x, y = round((tx + dx) * 4) / 4, round((ty + dy) * 4) / 4
                for rot, x0, y0, x1, y1 in shapes:
                    box = (x + x0, y + y0, x + x1, y + y1)
                    if self.free(box, regions):
                        d = math.hypot(x - tx, y - ty)
                        if best is None or d < best[0] - 1e-9:
                            best = (d, x, y, rot, box)
        if best is None:
            raise SystemExit(f"no room for {fp.GetReference()} near {target}")
        _, x, y, rot, box = best
        at(fp, x, y, rot)
        self.boxes[False].append(box)
        return x, y


# ---------------------------------------------------------------- domains (PROPOSED)
SYS_REGION = (EDGE, EDGE, W - EDGE, BARRIER_Y - BARRIER_GAP / 2 - 0.3)
CELL_REGION = (EDGE, BARRIER_Y + BARRIER_GAP / 2 + 0.3, W - EDGE, L - EDGE)

NEAR = {  # decoupling and pin-local parts: (anchor ref, anchor pad)
    "C101": ("U101", "1"),
    "C102": ("U101", "1"),
    "C202": ("U201", "6"),
    "C206": ("U202", "4"),
    "C223": ("U203", "8"),
    "C501": ("U501", "3"),
    "C507": ("U502", "8"),
    "C508": ("U503", "5"),
    "C601": ("U601", "4"),
    "C602": ("U601", "4"),
    "C603": ("U601", "6"),
    "C301": ("U302", "8"),
    "C302": ("U301", "1"),
    "C303": ("U301", "16"),
    "C401": ("PS401", "2"),
    "C402": ("PS401", "4"),
    "C403": ("U401", "1"),
    "C404": ("U401", "5"),
    "C407": ("U402", "1"),
    "C408": ("U402", "5"),
    "NT101": ("J101", "1"),
    "NT102": ("J102", "1"),
    "NT103": ("Q101", "3"),
    "NT104": ("Q101", "2"),
    "NT201": ("RS101", "1"),
    "NT401": ("U401", "2"),
    "D101": ("Q101", "3"),
}
BIG_NETS = {
    "3V3A",
    "3V3_ISO",
    "3V3_SYS",
    "ISO_AGND",
    "ISO_DGND",
    "ISO_GND",
    "SYS_GND",
    "VREF",
    "12V_ISO",
    "AUX24",
    "AUX24_MOD",
    "ISO_DRV_GND",
}


def attractor(ref, fps, placed):
    if ref in NEAR:
        a, pad = NEAR[ref]
        return pad_xy(fps[a], pad)
    p = next(p for p in D.PARTS if p.ref == ref)
    nets = D.nets()
    pts = []
    for net in p.pins.values():
        if net is None or net in BIG_NETS:
            continue
        for r, pin in nets[net]:
            if r != ref and r in placed:
                pts.append(pad_xy(fps[r], pin))
    if not pts:
        return None
    return sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)


def place_all(board, fps):
    pk = Packer()
    placed = set()

    def fix_box(ref, x0, y0, rot):
        at(fps[ref], 0, 0, rot)
        bx0, by0, _, _ = crt_box(fps[ref])
        fix(ref, x0 - bx0, y0 - by0, rot)

    def fix(ref, x, y, rot=0, bottom=False):
        at(fps[ref], x, y, rot, bottom)
        if bottom:
            pk.block(crt_box(fps[ref]), bottom=True)
            pk.block(crt_box(fps[ref]))  # THT pads block the top too
        else:
            pk.add_fixed(fps[ref])
        placed.add(ref)

    # --- SYS end: daisy headers at the top edge, pin 1 marked; both orientations wireable (TS-MECH-07)
    fix_box("J301", EDGE + 0.5, EDGE + 0.6, 270)
    fix_box("J302", W / 2 + 0.5, EDGE + 0.6, 270)
    # --- barrier parts straddle BARRIER_Y on the right, so the cell side has a corridor beside the PWR_A island
    fix("U301", 38.3, BARRIER_Y, 270)  # side A (pins 1-8) up
    fix("PS401", PS401_X, BARRIER_Y - 3.81, 270)  # pins 1/2 (SYS) up, 3/4 (cell) down
    # --- PWR_A island (x < ISLAND_X1): bus A, the two RES_HI wire pads, Kelvin tap NT101
    fix("J101", 8.0, 37.5)
    fix("J103", 18.5, 34.0)
    fix("J105", 23.5, 39.5)
    fix("NT101", 8.0, 44.6, 270)
    # --- power stage at the RES_LO end: drains to the board edge, sources and shunt towards the isolated domain
    yq, xs = YQ, XS
    fix("Q101", xs - 6.0, yq, 270)
    fix("Q102", xs + 6.0, yq, 270)
    fix("RS101", xs, yq - 11.0)
    fix("D101", xs, yq + 10.7)
    fix("J104", 4.8, yq - 0.5)
    fix("J106", 4.8, yq + 8.0)
    fix("J102", 41.0, yq + 5.0)
    fix("NT103", 9.0, yq - 2.2, 90)  # VS_DA at the RES_LO pour next to the Q101 drain
    fix("NT102", 34.0, yq - 2.2, 90)  # VS_B at the PWR_B pour
    fix("NT104", 16.5, yq - 15.4, 90)  # driver return at the Q101 source pour (ADR-0002)
    fix("NT201", 12.5, yq - 15.4, 90)  # analog reference at the same star point
    fix("U101", 29.0, yq - 18.5, 0)
    # INA181 centred above the shunt pad gap; matched input filter symmetric (hand-routed Kelvin pair)
    fix("U201", xs, yq - 22.0, 0)
    fix("R201", xs - 2.3, yq - 18.0, 90)
    fix("R202", xs + 2.3, yq - 18.0, 90)
    fix("C201", xs, yq - 19.4, 0)
    pk.block((xs - 1.7, yq - 17.4, xs - 0.3, yq - 14.6))  # hand-routed Q101 gate via out of the shunt gap
    # --- NTC pads on the bottom over the resistor profiles (hand-fitted, through the clamp housing)
    fix("J201", RES_CENTRES_X[0], NTC_Y, 0, bottom=True)
    fix("J202", RES_CENTRES_X[1], NTC_Y, 0, bottom=True)
    # --- ICs of the isolated domain
    fix("U601", 40.0, 56.0, 0)  # MCU
    fix("U202", 12.0, 52.0, 0)  # TLV9064 node buffers
    fix("U501", 25.0, 58.0, 90)  # TLV1704 comparators
    fix("U203", 6.5, 63.5, 0)  # DNP fine V_DS
    fix("U502", 33.0, 65.0, 0)
    fix("U503", 34.0, 70.5, 0)
    fix("U401", 40.0, 37.0, 0)  # iso 3.3 V LDO in the corridor
    fix("U302", 34.0, 17.0, 0)  # RS-485 transceiver
    fix("U402", 45.5, 17.0, 0)  # primary LDO
    for hx, hy in HOLES:
        pk.block((hx - 3.0, hy - 3.0, hx + 3.0, hy + 3.0))
        pk.block((hx - 3.0, hy - 3.0, hx + 3.0, hy + 3.0), bottom=True)
    for r in POWER_RECTS.values():  # keep signal parts out of the power pours
        pk.block(r)
    pk.block(ISLAND)

    sys_refs, cell_refs = [], []
    for p in D.PARTS:
        if p.ref in placed:
            continue
        on_sys = all(n is None or n in D.SYS_NETS for n in p.pins.values())
        (sys_refs if on_sys else cell_refs).append(p.ref)

    def size(ref):
        x0, y0, x1, y1 = crt_box(fps[ref])
        return (x1 - x0) * (y1 - y0)

    for refs, region in ((sys_refs, [SYS_REGION]), (cell_refs, [CELL_REGION])):
        todo = sorted(refs, key=lambda r: (r not in NEAR, -size(r)))
        rounds = 0
        while todo:
            rounds += 1
            nxt = []
            for ref in todo:
                t = attractor(ref, fps, placed)
                if t is None and rounds < 4:
                    nxt.append(ref)
                    continue
                if t is None:
                    t = ((region[0][0] + region[0][2]) / 2, (region[0][1] + region[0][3]) / 2)
                pk.place(fps[ref], t, region)
                placed.add(ref)
            todo = nxt
    return pk


def outline(board):
    pts = [(0, 0), (W, 0), (W, L), (0, L)]
    for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I_MM(*a))
        seg.SetEnd(pcbnew.VECTOR2I_MM(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)


def rect(board, layer, x0, y0, x1, y1, width=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_RECT)
    s.SetStart(pcbnew.VECTOR2I_MM(x0, y0))
    s.SetEnd(pcbnew.VECTOR2I_MM(x1, y1))
    s.SetLayer(layer)
    s.SetWidth(pcbnew.FromMM(width))
    board.Add(s)


def text(board, layer, s, x, y, size=1.0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(layer)
    t.SetPosition(pcbnew.VECTOR2I_MM(x, y))
    t.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
    board.Add(t)


def resistor_pair(board):
    """Measured pair on User.1 (reference only, not manufactured)."""
    u1 = pcbnew.User_1
    y0 = PAIR_Y_BODY_TOP
    for i in range(2):
        lip_out = PAIR_X0 if i == 0 else PAIR_X0 + 36.0
        prof = PAIR_X0 + 6.0 if i == 0 else PAIR_X0 + 21.0
        rect(board, u1, prof, y0, prof + 15.0, y0 + 60.0)
        rect(board, u1, lip_out, y0, lip_out + 6.0, y0 + 60.0, 0.08)
        cx = prof + 7.5
        for yy in (y0 - 12.5, y0 + 60.0):
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pcbnew.VECTOR2I_MM(cx, yy))
            s.SetEnd(pcbnew.VECTOR2I_MM(cx, yy + 12.5))
            s.SetLayer(u1)
            s.SetWidth(pcbnew.FromMM(0.4))
            board.Add(s)
    for hx, hy in ((3.15, 7.9), (3.15, 52.1), (38.85, 7.9), (38.85, 52.1)):
        c = pcbnew.PCB_SHAPE(board)
        c.SetShape(pcbnew.SHAPE_T_CIRCLE)
        c.SetCenter(pcbnew.VECTOR2I_MM(PAIR_X0 + hx, y0 + 60.0 - hy))
        c.SetEnd(pcbnew.VECTOR2I_MM(PAIR_X0 + hx + 1.75, y0 + 60.0 - hy))
        c.SetLayer(u1)
        c.SetWidth(pcbnew.FromMM(0.08))
        board.Add(c)
    text(board, u1, "resistor pair (measured 13-12-2026), proposed position", W / 2, y0 + 30.0, 0.8)


def mounting_holes(board):
    for i, (hx, hy) in enumerate(HOLES, 1):
        fp = pcbnew.FootprintLoad(str(LIBROOT / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i}")
        fp.SetValue("M3 clamp housing")
        fp.SetAttributes(
            fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        )
        fp.SetPosition(pcbnew.VECTOR2I_MM(hx, hy))
        board.Add(fp)


def labels(board):
    """Wiring labels for hand assembly (top) and revision / domain marks (bottom, single-sided board)."""

    def t(layer, s, x, y, size=1.0, mirror=False):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(s)
        tx.SetLayer(layer)
        tx.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        tx.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
        tx.SetTextThickness(pcbnew.FromMM(0.15 * size))
        tx.SetMirrored(mirror)
        board.Add(tx)

    f, b = pcbnew.F_SilkS, pcbnew.B_SilkS
    t(f, "PWR_A", 8.0, 30.4)
    t(f, "R HI", 21.0, 44.2, 0.8)
    t(f, "R LO", 4.8, 87.6, 0.8)
    t(f, "PWR_B", 44.0, 89.0)
    t(b, "LC200 rev. A  RC1  13-12-2026", W / 2, 66.0, 1.2, True)
    t(b, "NOT FOR SERIES PRODUCTION", W / 2, 68.0, 0.9, True)
    t(b, "SYS", 10.0, BARRIER_Y - 3.0, 1.0, True)
    t(b, "CELL", 10.0, BARRIER_Y + 3.0, 1.0, True)
    t(b, "NTC1", RES_CENTRES_X[0], NTC_Y + 3.0, 0.8, True)
    t(b, "NTC2", RES_CENTRES_X[1], NTC_Y + 3.0, 0.8, True)
    for x0, x1 in ((5.0, 25.0), (34.0, 44.0)):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I_MM(x0, BARRIER_Y))
        s.SetEnd(pcbnew.VECTOR2I_MM(x1, BARRIER_Y))
        s.SetLayer(b)
        s.SetWidth(pcbnew.FromMM(0.2))
        board.Add(s)


def main():
    board = board_new()
    fps, _ = load_parts(board)
    place_all(board, fps)
    mounting_holes(board)
    labels(board)
    outline(board)
    resistor_pair(board)
    board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I_MM(0, L))  # drill/place origin: lower-left corner
    board.Save(str(OUT / "lc200.kicad_pcb"))
    print(f"placed {len(fps)} footprints on {W} x {L} mm")


if __name__ == "__main__":
    main()
