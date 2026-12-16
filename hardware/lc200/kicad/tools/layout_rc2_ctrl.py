#!/usr/bin/env python3
"""LC200 RC2 controller board (piggyback, 2 layers): placement, barrier, routing, ground pours (system python, pcbnew).

Geometry decisions (HW-010 §1, §2, §11; Vincent 13-12-2026):
- same outline as the power board, 50 x 82.5 mm (was 42 x 87.5; user 13-12), stacked on the
  same four nylon M3 standoff columns, which sit on
  the heat-set inserts of the bracket frame (bracket_rc2.INSERT_X, INSERT_Y)
- SYS end at the top: J303 SATA power connector at the short edge, then RS-485, primary LDO chain, PS401 input
- 4 mm barrier (= CA-IS3742LN creepage) across the board; only U301 and PS401 straddle it
- cell domain below: MCU, SWD, LEDs; J702 (2x13 box header) on the BOTTOM, plugging down into the 21 mm gap,
  laterally offset from J701 on the power board
- single-sided SMT on top; J702 and J303 are hand-soldered

Usage: python3 hardware/lc200/kicad/tools/layout_rc2_ctrl.py [passes]   (writes lc200_ctrl.kicad_pcb, routed)
Freerouting is not bit-reproducible: the routed board is the committed artifact, checked by DRC + schematic parity.
"""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
import bracket_rc2 as BR  # noqa: E402
import config_modes as CM  # noqa: E402
import copper_rev_a as CU  # noqa: E402
import layout_rev_a as LY  # noqa: E402
import lc200_rc2 as R  # noqa: E402
from check_netlist import parse  # noqa: E402
from generate import sheet_uuid, uid  # noqa: E402
from route_rev_a import remove_dangling_vias  # noqa: E402

OUT = R.OUT / "controller"
PROJECT = "lc200_ctrl"
PCB = OUT / f"{PROJECT}.kicad_pcb"
LIBROOT = LY.LIBROOT

W = 50.0  # REQ Vincent 13-12: same outline as the power board (50 mm since 13-12, user: wider board)
PX = (W - BR.M.PAIR_W) / 2  # board x of the resistor pair's x = 0
L = BR.power_board_length()  # 82.5 (user 13-12; was 87.5)
Y_BODY0 = L / 2 - BR.M.BODY_L / 2  # board y of the resistor body end (11.25)
SATA_ROW_Y = 8.25 - 2.80  # HW-016 F-2: contact row = front (8.25 ahead) at -2.80
DY = Y_BODY0 - 13.75  # shift of the body-relative placement made at 87.5 mm (-2.5)
EDGE = 0.8
CD = -1.5  # cell side moved up a little more: the SYS side has room, the cell side lost 2.5 mm
BARRIER_Y = 41.0 + DY + CD  # PROPOSED (37.0)
BARRIER_GAP = LY.BARRIER_GAP  # 4 mm, CA-IS374x SOIC16-NB creepage
PAIR_HOLES = tuple((x, Y_BODY0 + y) for y in (BR.INSERT_Y, BR.M.BODY_L - BR.INSERT_Y) for x in BR.INSERT_X)
HOLES = tuple((x + PX, y) for x, y in PAIR_HOLES)  # board coordinates
HOLE_RING = 3.25  # RA-002 m7 (deviation, HW-015 §6): copper-free r = M3 screw head 2.75 + 0.5; r 4 does not place
EDGE_CLEARANCE = 0.5  # RA-002 m9; pours inset EDGE_CLEARANCE + 0.1, track/via keep-out 0.55 along the edge
HOLE_KEEPOUT = 3.0  # M3 cylinder head (DIN 912, 5.5 mm) + 0.25 on top; nylon standoff hex below
SYS_REGION = (EDGE, EDGE, W - EDGE, BARRIER_Y - BARRIER_GAP / 2 - 0.3)
CELL_REGION = (EDGE, BARRIER_Y + BARRIER_GAP / 2 + 0.3, W - EDGE, L - EDGE)
PS401_X = 13.35  # HW-013 §9: PS401 and U301 moved left so tower A/B fit along the right edge
TWO = (pcbnew.F_Cu, pcbnew.B_Cu)
COLLAR_HOLE = CM.SOCKET_COLLAR_D + 1.0  # HW-013 §8: collar + 2 x 0.5 mounting tolerance (ASSUME until O-21)
KEEPOUT_CELL = CM.SOCKET_COLLAR_D / 2 + 0.5 + 0.5  # metal + tolerance + 0.5 to the module's own cell copper
KEEPOUT_SYS = CM.SOCKET_COLLAR_D / 2 + 0.5 + CM.BARRIER_GAP  # option (a): 3D conductor keepout towards SYS copper

NEAR = {
    "C301": ("U302", "8"),
    "C302": ("U301", "1"),
    "C303": ("U301", "16"),
    "C401": ("PS401", "2"),
    "C402": ("PS401", "4"),
    "C407": ("U402", "1"),
    "C408": ("U402", "5"),
    "C601": ("U601", "4"),
    "C602": ("U601", "4"),
    "C603": ("U601", "6"),
    "R307": ("U302", "1"),
    "R408": ("U402", "5"),
    "TP402": ("U402", "5"),
    "TP411": ("U402", "1"),
    "TP301": ("U301", "5"),
    "TP302": ("U301", "3"),
    "TP303": ("U301", "6"),
    "TP304": ("U301", "12"),
    "TP305": ("U301", "14"),
    "TP306": ("U301", "11"),
    "TH601": ("U601", "17"),
}
BIG = {"3V3_ISO", "3V3_SYS", "ISO_DGND", "SYS_GND", "12V_ISO", "AUX24", "AUX24_MOD"}
NETCLASSES = {
    "Supply": (0.4, 0.2, ("AUX24", "AUX24_MOD", "SYS_GND", "3V3_SYS", "ISO_DGND", "3V3_ISO", "12V_ISO", "LDOP_IN")),
    "Chain": (0.4, 0.2, ("LDOP_IN1", "LDOP_IN2", "LDOP_IN3")),
}


def board_new():
    board = pcbnew.NewBoard(str(PCB))
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    board.SetCopperLayerCount(2)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(pcbnew.FromMM(0.2))
    nc.SetTrackWidth(pcbnew.FromMM(0.2))  # signals (mA); JLCPCB 2-layer min 0.127 (VERIFY at order)
    nc.SetViaDiameter(pcbnew.FromMM(0.6))
    nc.SetViaDrill(pcbnew.FromMM(0.3))
    ds.m_MinThroughDrill = pcbnew.FromMM(0.3)
    ds.m_ViasMinSize = pcbnew.FromMM(0.5)
    ds.m_TrackMinWidth = pcbnew.FromMM(0.15)  # LQFP neck-downs; JLCPCB 2-layer min 0.127 (VERIFY at order)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(EDGE_CLEARANCE)
    return board


def schematic_net_names():
    with tempfile.TemporaryDirectory() as tmp:
        net = Path(tmp) / "ctrl.net"
        subprocess.run(
            ["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(net),
             str(OUT / f"{PROJECT}.kicad_sch")],
            check=True, capture_output=True,
        )  # fmt: skip
        tree = parse(net.read_text())
    nets_node = next(x for x in tree if isinstance(x, list) and x and x[0] == "nets")
    out = {}
    for n in nets_node[1:]:
        full = next(x[1] for x in n if isinstance(x, list) and x[0] == "name")
        out[full.split("/")[-1]] = full
    return out


def load_parts(board, design):
    full = schematic_net_names()
    nets = {}
    for name in sorted(design.nets()):
        ni = pcbnew.NETINFO_ITEM(board, full[name])
        board.Add(ni)
        nets[name] = ni
    fps = {}
    for p in design.PARTS:
        lib, name = p.footprint.split(":")
        path = OUT / f"{PROJECT}.pretty" if lib == "lc200" else LIBROOT / f"{lib}.pretty"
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
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I_MM(0.5, 0.5))
        fp.Reference().SetTextThickness(pcbnew.FromMM(0.08))
        for pad in fp.Pads():
            net = p.pins.get(pad.GetNumber())
            if net:
                pad.SetNet(nets[net])
            elif pad.GetNumber() and (nc := LY.unconnected_net(full, p.ref, pad.GetNumber())):
                if nc not in nets:
                    nets[nc] = pcbnew.NETINFO_ITEM(board, nc)
                    board.Add(nets[nc])
                pad.SetNet(nets[nc])
        board.Add(fp)
        fps[p.ref] = fp
    return fps


def place_all(design, fps):
    pk = LY.Packer()
    placed = set()
    part = {p.ref: p for p in design.PARTS}
    nets = design.nets()

    def fix(ref, x, y, rot=0, bottom=False):  # pair x (0..42) and y as laid out at 87.5 mm, body-relative
        x, y = x + PX, y + DY
        LY.at(fps[ref], x, y, rot, bottom)
        if bottom:
            pk.block(LY.crt_box(fps[ref]), bottom=True)
            bb = fps[ref].GetBoundingBox(False, False)
            pads = [p.GetBoundingBox() for p in fps[ref].Pads()]
            x0 = min(pcbnew.ToMM(b.GetLeft()) for b in pads) - 0.5
            y0 = min(pcbnew.ToMM(b.GetTop()) for b in pads) - 0.5
            x1 = max(pcbnew.ToMM(b.GetRight()) for b in pads) + 0.5
            y1 = max(pcbnew.ToMM(b.GetBottom()) for b in pads) + 0.5
            pk.block((x0, y0, x1, y1))  # THT pads block the top side too
            del bb
        else:
            pk.add_fixed(fps[ref])
        placed.add(ref)

    # HW-016 F-2 (Vincent 16-12): the Hanbo ears (29.40 wide, 2.79 behind the contacts) must clear the M3 heads of
    # H1/H2: mating face 2.80 past the top edge, contact row at board y 5.45 (ears 0.30 from the H1 courtyard)
    fix("J303", BR.M.PAIR_W / 2, SATA_ROW_Y - DY, 0)
    fix("U301", 23.75, BARRIER_Y - DY, 270)  # fix() adds DY back; side A (pins 1-8, SYS) up; HW-013 §9 moved left
    fix("PS401", PS401_X, BARRIER_Y - DY - 3.81, 270)  # pins 1/2 (SYS) up, 3/4 (cell) down
    fix("U302", 21.0, 20.5, 0)
    fix("U402", 10.0, 21.5, 0)
    for half, (bx, by) in CM.B2B.items():  # HW-012: BCS bottom-entry sockets on top, over the J701x hole pattern
        fix("J702" + half, bx - PX, by - DY, 0)
    fix("U601", 20.0, 60.0 + CD, 0)  # HW-013 §9: right of the board-to-board columns
    fix("J601", 2.2, 66.5 + CD, 0)  # SWD at the left edge below the columns, only via a USB isolator (HW-010 §5)
    fix("J603", 10.0, 69.5 + CD, 0)  # reserve I/O below the MCU, next to SWD (HW-008)
    fix("TP413", 36.0, 81.0, 0)  # injection point in the free strip at the far end, warning below (HW-008 rule 6)
    for t, (tx, ty) in CM.TERMINALS.items():  # HW-013: tower collars, no parts on either side
        k = KEEPOUT_SYS if t in CM.sys_side_terminals() else KEEPOUT_CELL
        for side in (False, True):
            pk.block((tx - k, ty - k, tx + k, ty + k), bottom=side)
    for hx, hy in HOLES:  # no pads inside the copper-free ring: a cross of two rects covers the circle
        k, c = HOLE_RING, 0.725 * HOLE_RING  # c > r / sqrt(2)
        for side in (False, True):
            pk.block((hx - k, hy - c, hx + k, hy + c), bottom=side)
            pk.block((hx - c, hy - k, hx + c, hy + k), bottom=side)

    def attractor(ref):
        if ref in NEAR:
            a, pad = NEAR[ref]
            return LY.pad_xy(fps[a], pad)
        pts = []
        for net in part[ref].pins.values():
            if net is None or net in BIG:
                continue
            for r, pin in nets[net]:
                if r != ref and r in placed:
                    pts.append(LY.pad_xy(fps[r], pin))
        if not pts:
            return None
        return sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)

    def size(ref):
        x0, y0, x1, y1 = LY.crt_box(fps[ref])
        return (x1 - x0) * (y1 - y0)

    sys_refs, cell_refs = [], []
    for p in design.PARTS:
        if p.ref in placed:
            continue
        (sys_refs if all(n is None or n in design.SYS_NETS for n in p.pins.values()) else cell_refs).append(p.ref)
    for refs, region in ((sys_refs, SYS_REGION), (cell_refs, CELL_REGION)):
        todo = sorted(refs, key=lambda r: (r not in NEAR, -size(r)))
        rounds = 0
        while todo:
            rounds += 1
            nxt = []
            for ref in todo:
                t = attractor(ref)
                if t is None and rounds < 4:
                    nxt.append(ref)
                    continue
                if t is None:
                    t = ((region[0] + region[2]) / 2, (region[1] + region[3]) / 2)
                pk.place(fps[ref], t, [region])
                placed.add(ref)
            todo = nxt


def outline(board, notch=None):
    """Rectangle; notch = (x, y, r): a round cut-out that crosses the far edge (HW-013: tower L)."""
    if notch:
        nx, ny, r = notch
        h = math.sqrt(r * r - (L - ny) ** 2)
        pts = [(0, 0), (W, 0), (W, L), (nx + h, L), (nx - h, L), (0, L)]
    else:
        pts = [(0, 0), (W, 0), (W, L), (0, L)]
    for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
        seg = pcbnew.PCB_SHAPE(board)
        if notch and a == (nx + h, L):
            seg.SetShape(pcbnew.SHAPE_T_ARC)
            seg.SetArcGeometry(pcbnew.VECTOR2I_MM(*a), pcbnew.VECTOR2I_MM(nx, ny - r), pcbnew.VECTOR2I_MM(*b))
        else:
            seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
            seg.SetStart(pcbnew.VECTOR2I_MM(*a))
            seg.SetEnd(pcbnew.VECTOR2I_MM(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)


def tower_cutouts(board):
    """HW-013 §8/§9: collar holes at A/B as Edge.Cuts circles (board cut-outs, like the notch at L in outline());
    conductor keep-outs from the metal. No footprint: freerouting's SES import cannot place an unnamed one."""
    for t, (tx, ty) in CM.TERMINALS.items():
        if ty + COLLAR_HOLE / 2 < L - EDGE:
            c = pcbnew.PCB_SHAPE(board)
            c.SetShape(pcbnew.SHAPE_T_CIRCLE)
            c.SetCenter(pcbnew.VECTOR2I_MM(tx, ty))
            c.SetEnd(pcbnew.VECTOR2I_MM(tx + COLLAR_HOLE / 2, ty))
            c.SetLayer(pcbnew.Edge_Cuts)
            c.SetWidth(pcbnew.FromMM(0.05))
            board.Add(c)
        k = KEEPOUT_SYS if t in CM.sys_side_terminals() else KEEPOUT_CELL
        pts = [(tx + k * math.cos(a * math.pi / 18), ty + k * math.sin(a * math.pi / 18)) for a in range(36)]
        z = CU.zone(board, None, pts, TWO, 0, name=f"TOWER_{t}")
        z.SetIsRuleArea(True)
        for f in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowZoneFills):
            f(True)
        z.SetDoNotAllowPads(False)  # the collar's own NPTH; parts are kept out by the packer (place_all)
        z.SetDoNotAllowFootprints(False)


def mounting_holes(board):
    for i, (hx, hy) in enumerate(HOLES, 1):
        fp = pcbnew.FootprintLoad(str(LIBROOT / "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i}")
        fp.SetValue("M3 nylon standoff")
        fp.SetAttributes(
            fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
        )
        fp.Reference().SetLayer(pcbnew.F_Fab)
        for g in fp.GraphicalItems():  # courtyard = screw head + 0.25 (HOLE_KEEPOUT), not the generic 3.45 mm
            if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd) and g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                g.SetEnd(g.GetCenter() + pcbnew.VECTOR2I_MM(HOLE_KEEPOUT, 0))
        fp.SetPosition(pcbnew.VECTOR2I_MM(hx, hy))
        board.Add(fp)


def labels(board, fps):
    def t(layer, s, x, y, size=1.0, mirror=False):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(s)
        tx.SetLayer(layer)
        tx.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        tx.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
        tx.SetTextThickness(pcbnew.FromMM(0.15 * size))
        tx.SetMirrored(mirror)
        board.Add(tx)

    b = pcbnew.B_SilkS  # top side is full; all marks on the bottom (mirrored)
    t(b, "24 V - NIET VOOR PC", W / 2, 3.5, 1.0, True)
    t(b, "SYS", 5.0, BARRIER_Y - 3.5, 1.0, True)
    t(b, "CELL", 5.0, BARRIER_Y + 3.5, 1.0, True)
    t(b, "SWD via USB-isolator", 11.0, 79.5, 0.8, True)  # left of the tower-L notch (HW-013 §9)
    t(b, "LC200 RC2 controller", 40.5, 76.2, 0.8, True)
    t(b, "NOT FOR SERIES", 40.5, 77.6, 0.8, True)
    t(b, "PRODUCTION", 40.5, 79.0, 0.8, True)
    t(b, "J702A/B <- J701A/B", 40.5, 80.4, 0.8, True)
    x, y = LY.pad_xy(fps["TP413"], "1")  # HW-008 rule 6: warning at every injection point
    t(pcbnew.F_SilkS, "EXT 3V3: ALLEEN ZWEVEND", min(max(x, 13.0), W - 9.5), y - 1.8, 0.8)  # top, at the pad
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I_MM(0.8, BARRIER_Y))
    s.SetEnd(pcbnew.VECTOR2I_MM(W - 0.8, BARRIER_Y))
    s.SetLayer(b)
    s.SetWidth(pcbnew.FromMM(0.2))
    board.Add(s)


VIA = (0.6, 0.3)  # netclass via (diameter, drill); the power board sets RA-002 m9 0.5/0.25


def netclasses(board):
    ns = board.GetDesignSettings().m_NetSettings
    for name, (tw, cl, members) in NETCLASSES.items():
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(pcbnew.FromMM(tw))
        nc.SetClearance(pcbnew.FromMM(cl))
        nc.SetViaDiameter(pcbnew.FromMM(VIA[0]))
        nc.SetViaDrill(pcbnew.FromMM(VIA[1]))
        ns.SetNetclass(name, nc)
        for n in members:
            ns.SetNetclassPatternAssignment(n, name)
            ns.SetNetclassPatternAssignment(f"*/{n}", name)
    ns.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.21))  # router margin: freerouting rounds down ~3 um
    ns.RecomputeEffectiveNetclasses()
    board.SynchronizeNetsAndNetClasses(True)


def barrier(board):
    b, g = BARRIER_Y, BARRIER_GAP / 2
    n0, n1 = (
        PX + PS401_X - 1.9,
        PX + PS401_X + 1.9,
    )  # notch: PS401 pins 2/3 sit in the band; its own pin pitch rules there
    pts = [(0, b - g), (n0, b - g), (n0, b - 0.3), (n1, b - 0.3), (n1, b - g), (W, b - g)]
    pts += [(W, b + g), (n1, b + g), (n1, b + 0.3), (n0, b + 0.3), (n0, b + g), (0, b + g)]
    z = CU.zone(board, None, pts, TWO, 0, name="BARRIER")
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)


def ground_pours(board):
    b, g, e = BARRIER_Y, BARRIER_GAP / 2, EDGE_CLEARANCE + 0.1
    CU.zone(board, "SYS_GND", CU.box((e, e, W - e, b - g)), TWO, 1, clearance=0.25, full=True)
    CU.zone(board, "ISO_DGND", CU.box((e, b + g, W - e, L - e)), TWO, 1, clearance=0.25, full=True)


def _rule_area(board, pts, name, fills=True):
    z = CU.zone(board, None, pts, TWO, 0, name=name)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(fills)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)


def hole_rings(board):
    """RA-002 m7: no copper within HOLE_RING of the M3 holes (screw head on top, standoff below)."""
    for hx, hy in HOLES:
        n = 24
        a = [2 * math.pi * k / n for k in range(n)]
        _rule_area(board, [(hx + HOLE_RING * math.cos(t), hy + HOLE_RING * math.sin(t)) for t in a], "R1_RING")


def edge_keepout(board, w=0.55):
    """Freerouting ignores the copper-to-edge rule: no tracks or vias within w of the outline."""
    for r in ((0, 0, W, w), (0, L - w, W, L), (0, 0, w, L), (W - w, 0, W, L)):
        _rule_area(board, CU.box(r), "EDGE_KEEPOUT", fills=False)


def widen_necks(board, w_min=0.15):
    """Freerouting necks down between the 1.27 mm SATA pads; JLCPCB 2-layer minimum is 0.127 mm (VERIFY)."""
    n = 0
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetWidth() < pcbnew.FromMM(w_min):
            t.SetWidth(pcbnew.FromMM(w_min))
            n += 1
    return n


def route(board, passes):
    with tempfile.TemporaryDirectory() as tmp:
        dsn, ses = Path(tmp) / "ctrl.dsn", Path(tmp) / "ctrl.ses"
        if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
            raise SystemExit("DSN export failed")
        log = subprocess.run(
            ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(passes), "-mt", "8", "--gui.enabled=false"],
            capture_output=True, text=True, timeout=1800,
        )  # fmt: skip
        tail = [ln for ln in log.stdout.splitlines() + log.stderr.splitlines() if "unrouted" in ln]
        print("\n".join(tail[-3:]))
        if not ses.exists() or not pcbnew.ImportSpecctraSES(board, str(ses)):
            raise SystemExit("freerouting / SES import failed")


def main(passes: int = 50):  # HW-016 F-2: sweep 20..80 after the THT SATA, 50 routes completely
    design = R.boards()[1]
    board = board_new()
    fps = load_parts(board, design)
    place_all(design, fps)
    mounting_holes(board)
    labels(board, fps)
    lx, ly = CM.TERMINALS["L"]
    outline(board, (lx, ly, COLLAR_HOLE / 2) if ly + COLLAR_HOLE / 2 > L - EDGE else None)
    tower_cutouts(board)
    netclasses(board)
    barrier(board)
    hole_rings(board)
    edge_keepout(board)
    board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I_MM(0, L))
    board.Save(str(PCB))
    if passes:
        board = pcbnew.LoadBoard(str(PCB))
        route(board, passes)
        print(f"widened {widen_necks(board)} neck-downs")
        ground_pours(board)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        print(f"removed {remove_dangling_vias(board)} dangling vias")
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(str(PCB))
    print(f"{len(fps)} footprints on {W} x {L} mm, holes {HOLES}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 50)
