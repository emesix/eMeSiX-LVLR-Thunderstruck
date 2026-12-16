#!/usr/bin/env python3
"""LC200 RC2 power board (4 layers): placement, R1 keep-outs, power pours, routing (system python, pcbnew).

Geometry (HW-010 §11, bracket_rc2; PROPOSED where not measured):
- 50 x 82.5 mm (user 13-12: 42 mm did not route on 4 layers; 87.5 too long for the heatsink), centred over
  the 42 mm pair; body under y 11.25..71.25; wire pads J103/J105 (PWR_A) and J104/J106 (RES_LO) 2.5 mm inward of
  the lead holes (wires bent in), x 17.5 / 32.5
- frame platforms under y 7.75..17.75 and 69.75..79.75: no bolt nuts, pin tails or bottom parts there; the M6 bus
  bolts J101/J102 sit over the body zone (nut in the 12.3 mm gap)
- four standoff holes (nylon, inserts) and four access holes over the lip screws (CHASSIS); 8 mm copper-free ring on
  all layers around each (RA-001 R1)
- power stage at the RES_LO end: RES_LO strip + Q101 drain pocket (left), PWR_B pocket with Q102 drain (right),
  D101 bridging both pockets, sources up into ISO_GND / SRC_B with RS101 between them; PWR_A on L3/L4 from the wire
  pads to J101, PWR_B on L3/L4 from the Q102 pocket to J102; ISO_AGND plane on L2 under the signal area
- J701 (2x13 box header) vertical at the left, pin tails clear of the platform
- small parts on top; the 26 test pads on the BOTTOM in the body zone: bench side (HW-011 §2), no assembly cost

Usage: python3 hardware/lc200/kicad/tools/layout_rc2_power.py [passes]   (0 = placement and pours only)
"""

import math
import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
import bracket_rc2 as BR  # noqa: E402
import config_modes as CM  # noqa: E402
import copper_rev_a as CU  # noqa: E402
import layout_rc2_ctrl as C  # noqa: E402
import layout_rev_a as LY  # noqa: E402
import lc200_rc2 as R  # noqa: E402
import stack_study as S  # noqa: E402
from route_rev_a import remove_dangling_vias  # noqa: E402

OUT = R.OUT / "power"
PROJECT = "lc200_power"
PCB = OUT / f"{PROJECT}.kicad_pcb"
LAYERS = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)

W = 50.0  # user 13-12: wider board (4 layers at 42 mm did not route); RC1 width, centred over the pair
PX = (W - BR.M.PAIR_W) / 2  # board x of the pair's x = 0 (4 mm overhang each side)
L, EDGE = C.L, C.EDGE
Y_BODY0, DY = C.Y_BODY0, C.DY  # DY: shift of the placement made at 87.5 mm (-2.5)
HOLES = tuple((x + PX, y) for x, y in C.PAIR_HOLES)  # standoff columns on the bracket inserts
ACCESS = tuple((x + PX, Y_BODY0 + y) for x, y in BR.lip_holes())  # over the lip screws (CHASSIS)
RING_R = 4.0  # RA-001 R1: copper-free ring 8 mm on all layers
BODY_ZONE = (Y_BODY0 + 4.0 + 0.75, L - Y_BODY0 - 4.0 - 0.75)  # bottom side free of the frame platforms (16..66.5)
WIRE_Y = (Y_BODY0 - BR.wire_pad_from_body(), L - Y_BODY0 + BR.wire_pad_from_body())  # 4.0, 78.5: wires bent in 2.5
WIRE_X = tuple(x + PX for x in BR.M.PROFILE_CENTRES)  # 17.5, 32.5
NUT_R = 8.0  # PROPOSED M6 bolt head + washer under the towers J101/J102/J107 (bottom side keep-out)
SS = -6.0  # HW-013 §9: power stage (Q101/Q102/RS101 and their pours) 6 mm up, room for D101 + tower L
WIRE_X_B = (
    WIRE_X[0] - BR.WIRE_PAD_B_SHIFT,
    WIRE_X[1] + BR.WIRE_PAD_B_SHIFT,
)  # HW-013 §9: B-end wire pads 1.75 mm out, tower L between
TOWERS = {"J101": "A", "J102": "B", "J107": "L"}  # config_modes.TERMINALS
# HW-014 §4/§7: no test pads (cell metal) within ISO_CLEARANCE of the fin reservation under Q101/Q102
FIN_KEEPOUT = (
    S.FIN_ZONE[0] - S.ISO_CLEARANCE,
    S.FIN_ZONE[1] - S.ISO_CLEARANCE,
    S.FIN_ZONE[2] + S.ISO_CLEARANCE,
    S.FIN_ZONE[3] + S.ISO_CLEARANCE,
)

# power copper (PROPOSED): name -> (net, rect, layers). Same-net zones overlap by OVL: zones that only touch along an
# edge do not join when filled (16-12: Q101 sources were cut off from RS101, the PWR_B pocket from J102)
OVL = 1.0
ZI = 0.6  # pour inset from the board edge: RA-002 m9 edge clearance 0.5 + 0.1
POWER = {
    "RES_LO_POCKET": ("RES_LO", (PX + 8.6, 63.6 + DY + SS, PX + 20.0, L - ZI), LAYERS),
    "RES_LO_L": ("RES_LO", (PX + 15.0, 70.4, PX + 27.0, L - ZI), LAYERS),  # tower L foot
    "RES_LO_STRIP": ("RES_LO", (ZI, 79.6 + 2 * DY, W - ZI, L - ZI), LAYERS),  # follows the wire pads (full shift)
    "PWR_B_POCKET": ("PWR_B", (PX + 22.0, 63.6 + DY + SS, PX + 34.0, 78.8 + 2 * DY + SS), LAYERS),
    "PWR_B_LINK": ("PWR_B", (PX + 32.0, 54.4, PX + 38.5, 58.5), (pcbnew.F_Cu,)),  # F.Cu pocket -> J102 pad (16-12)
    "PWR_B_CHANNEL": ("PWR_B", (PX + 22.0, 38.6 + DY, W - ZI, 63.6 + DY + SS + OVL), (pcbnew.In2_Cu, pcbnew.B_Cu)),
    "ISO_GND": ("ISO_GND", (PX + 9.6, 57.0 + DY + SS, PX + 20.6, 62.6 + DY + SS), LAYERS),  # Q101 sources
    "ISO_GND_RS": ("ISO_GND", (PX + 15.8, 49.4 + DY + SS, PX + 20.6, 57.0 + DY + SS + OVL), LAYERS),  # to RS101 pin 1
    "SRC_B": ("SRC_B", (PX + 22.4, 48.6 + DY + SS, PX + 33.4, 62.6 + DY + SS), (pcbnew.F_Cu, pcbnew.In1_Cu)),
    "PWR_A": ("PWR_A", (ZI, ZI, W - ZI, 35.6 + DY), (pcbnew.In2_Cu, pcbnew.B_Cu)),
}
TOP_BLOCKS = [r for n, r, ly in POWER.values() if pcbnew.F_Cu in ly]

# --- power routing (16-12, mandate Vincent 15-12): protected current paths and pre-routed critical nets -------------
# Freerouting cuts pours freely (16-12: 331 track segments through PWR_A on In2/B). The 28 A paths therefore get
# track keep-outs (vias allowed); the critical nets are laid down and locked before freerouting runs.
PWR_A_PATH = ((ZI, ZI, W - ZI, 6.0), (26.0, ZI, 38.0, 31.5), (26.0, 23.4, W - ZI, 31.5))  # B.Cu wire pads -> J101
PWR_B_PATH = ((26.0, 43.5, W - ZI, 63.6 + DY + SS + OVL),)  # B.Cu pocket -> J102
SOURCE_LINKS = ((26.4, 47.7, 37.4, 49.3), (15.5, 47.7, 24.6, 49.3))  # F.Cu RS101 <-> FET sources (SRC_B, ISO_GND)
POCKETS = ("RES_LO_POCKET", "RES_LO_L", "RES_LO_STRIP", "PWR_B_POCKET", "ISO_GND", "ISO_GND_RS")  # In2/B: no tracks
GATE_X = 25.3  # gate trunk corridor: ISO_GND x1 24.6 | PWR_B channel x0 26.0 (In2/B), SRC_B x0 26.4 (F.Cu)
GATE_Y0 = 40.3  # top of the In2 trunk (above ISO_GND_RS y0 40.9); freerouting joins the driver side here
KELVIN = {"3": (27.5, 40.0), "4": (28.1, 40.6)}  # RS101 tap -> exit above the shunt body (pair, 0.6 mm pitch)
TAPS = (  # (ref, pad, target): short F.Cu stub from a tap pad into its own power zone or tower pad
    ("NT101", "1", ("J101",)), ("NT102", "1", ("J102",)), ("NT103", "1", ("RES_LO_POCKET",)),
    ("DZ101", "2", ("ISO_GND_RS",)), ("R103", "2", ("ISO_GND",)),
)  # fmt: skip
TOP_RESERVED = ((24.6, 39.5, 26.4, 54.1), (26.8, 39.4, 28.7, 41.4), (20.9, 39.2, 21.5, 41.0))  # gate, Kelvin, DZ stub
# ISO_GND star column on the left edge of ISO_GND_RS (x0 19.8, RS101 pad 1 from x 22.2): pad 1 (ISO_GND) in the
# pour, pad 2 out to the left (ADR-0002)
STARS = {"NT104": 42.2, "NT401": 43.6, "NT201": 45.0}  # driver return, digital ground, analog ground
STAR_X = 20.2
DZ_XY = (22.85, 38.6)  # gate clamp: pad 2 (ISO_GND) x 21.2 down into the pour, pad 1 (GATE) at the trunk via
# RA-002 M7 / HW-013 §6 DfR: probe points reachable in the mounted stack. The 12.3 mm space under the power board is
# open along both long sides (air channel, HW-014 §5), so a bottom test pad <= 3 mm from a long edge can be probed
# from the side. V_DS(Q101) = tower L (RES_LO) against TP106.
STACK_TPS = (
    "TP101",
    "TP106",
    "TP201",
    "TP405",
    "TP501",
    "TP510",
)  # GATE, ISO_DRV_GND, I_FAST, ISO_AGND, OC_N, GATE_CMD
STACK_TP_EDGE = 3.0
ROUTE_MARGIN = 0.015  # freerouting works to the clearance + this, KiCad checks the clearance (rounded pads)
PACK_MARGIN = 0.375  # extra gap between courtyards (they already carry 0.25 mm): routing room. 16-12 sweep 0.1..0.6:
# >= 0.5 does not place, 0.1 left 26 open. Freerouting is deterministic but chaotic in these two parameters: the pair
# 0.375 / 0.015 routes completely (0 open, 0 DRC); neighbours leave 1..10 open (HW-015 §2)
VIA = (0.5, 0.25)  # RA-002 m9 (JLCPCB 4-layer min 0.3/0.15, VERIFY at order)
EDGE_CLEARANCE = 0.5  # RA-002 m9

NEAR = {k: v for k, v in LY.NEAR.items() if k[0] in "CN" or k == "D101"}
NEAR |= {
    "R101": ("U101", "2"),
    "R102": ("U101", "3"),
    "R103": ("Q101", "1"),
    "DZ101": ("Q101", "1"),
    "R105": ("U101", "5"),
    "R106": ("U101", "6"),
    "R107": ("U101", "1"),
    "U101": ("Q101", "1"),
    "U201": ("RS101", "4"),  # INA above the shunt, right of the Kelvin exit
    "R201": ("U201", "3"),  # Kelvin filter at the INA (both legs equal); the pair leaves the shunt pre-routed
    "R202": ("U201", "4"),
    "C201": ("U201", "3"),
    "U401": ("J701A", "1"),  # 16-12: isolated supply at the 12V_ISO entry (the net crossed the whole field)
    "R407": ("U401", "5"),
    "C404": ("U401", "5"),
    "FB401": ("R407", "2"),  # LDO -> R407 -> ferrite -> 3V3A: one chain at U401
    "C405": ("FB401", "2"),  # 3V3A bulk + HF behind the ferrite (16-12: no attractor, C406 ended at the edge)
    "C406": ("FB401", "2"),
    "R527": ("J701A", "6"),
    "C527": ("J701A", "6"),
}
# NTC3 "bij de FET's" (lc200_design, DNP): just above the Q101 source leads, over the In1 ISO_AGND plane. 16-12: the gap
# between Q101 and Q102 is boxed in by power copper on all layers (no ISO_AGND via possible, open in R18)
SPOTS = {"TH201": (16.0, 47.5)}
NTC_FILTERS = ("R231", "R233", "R235", "C230", "C231", "C232")  # 16-12: RC at the ADC pin, not across the board
BIG = {"3V3_ISO", "3V3A", "ISO_DGND", "ISO_AGND", "ISO_GND", "12V_ISO", "PWR_A", "PWR_B", "RES_LO", "SRC_B"}
NETCLASSES = {
    "Power": (0.6, 0.3, ("PWR_A", "RES_LO", "PWR_B", "SRC_B", "ISO_GND")),
    "Supply": (0.3, 0.15, ("12V_ISO", "DRV_VDD", "3V3_ISO", "3V3_ISO_REG", "3V3A", "ISO_DGND", "ISO_AGND")
               + ("ISO_DRV_GND", "GATE", "GATE_H", "GATE_L")),
    "Kelvin": (0.25, 0.15, ("SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N")),
}  # fmt: skip


def stack_near(design):
    """R3 series resistors and the NTC ADC filters next to the J701A/B pin of their MCU-side net."""
    j701 = {}
    for half, logical in R.STACK_SPLIT.items():
        for i, n in enumerate(logical):
            if R.STACK_PINOUT[str(n)]:
                j701[R.STACK_PINOUT[str(n)]] = ("J701" + half, str(i + 1))
    out = {}
    for p in design.PARTS:
        if (p.ref.startswith("R52") and p.ref != "R527") or p.ref in NTC_FILTERS:
            mcu = next(n for n in p.pins.values() if n in j701)
            out[p.ref] = j701[mcu]
    return out


def place_all(design, fps):
    pk = LY.Packer(margin=PACK_MARGIN)
    placed = set()
    part = {p.ref: p for p in design.PARTS}
    nets = design.nets()
    near = NEAR | stack_near(design)

    def fix(ref, x, y, rot=0, bottom=False, dy=DY):  # pair x (0..42); y as laid out at 87.5 mm, body-relative
        LY.at(fps[ref], x + PX, y + dy, rot, bottom)
        if bottom:
            box = LY.crt_box(fps[ref])
            pk.block(box, bottom=True)
            pk.block(box)  # THT
        else:
            pk.add_fixed(fps[ref])
        placed.add(ref)

    fix("J103", WIRE_X[0] - PX, WIRE_Y[0], dy=0)
    fix("J105", WIRE_X[1] - PX, WIRE_Y[0], dy=0)
    fix("J104", WIRE_X_B[0] - PX, WIRE_Y[1], dy=0)
    fix("J106", WIRE_X_B[1] - PX, WIRE_Y[1], dy=0)
    for half, (bx, by) in CM.B2B.items():  # HW-012 split column, pin 1 (board coords), rows along y
        fix("J701" + half, bx - PX, by, dy=0)
    for ref, t in TOWERS.items():  # HW-013: the three towers, positions from config_modes
        fix(ref, CM.TERMINALS[t][0] - PX, CM.TERMINALS[t][1], dy=0)
    fix("Q101", 14.4, 64.5 + SS, 270)  # sources up, drain tab down into the RES_LO pocket
    fix("Q102", 27.6, 64.5 + SS, 270)  # sources up, drain tab down into the PWR_B pocket
    fix("RS101", 23.7, 53.0 + SS, 0)
    fix("D101", 21.0, 66.4, 0, dy=0)  # under the FET tabs, above tower L; K (RES_LO) left, A (PWR_B) right
    for ref, y in STARS.items():
        fix(ref, STAR_X - PX, y, 180, dy=0)
    fix("DZ101", DZ_XY[0] - PX, DZ_XY[1], 180, dy=0)
    fix("R103", 25.1 - PX, 53.0, 270, dy=0)  # gate pull-down in the corridor, GATE pad up at the gate via
    fix("C103", 33.5 - PX, 67.65, 90, dy=0)  # DNP snubber next to D101: C103.2 in the PWR_B pocket
    fix("R104", 32.0 - PX, 71.6, 0, dy=0)  # R104.1 in RES_LO_L; SNUB between them (pre-routed)
    fix("J201", 19.6, 38.0, 0, bottom=True)  # NTC pads over resistor 1 (x 6..21), wire down to the body
    fix("J202", 23.4, 38.0, 0, bottom=True)  # over resistor 2 (x 21..36)
    for hx, hy in HOLES + ACCESS:
        for side in (False, True):
            pk.block((hx - RING_R, hy - RING_R, hx + RING_R, hy + RING_R), bottom=side)
    for rect in TOP_BLOCKS:
        pk.block(rect)
    for ref in TOWERS:
        x, y = LY.pad_xy(fps[ref], "1")
        pk.block((x - NUT_R, y - NUT_R, x + NUT_R, y + NUT_R), bottom=True)
    pk.block(FIN_KEEPOUT, bottom=True)
    for rect in TOP_RESERVED:
        pk.block(rect)
    pk.block(TOP_RESERVED[0], bottom=True)  # gate vias in the corridor: no test pads under them
    for rect in PWR_A_PATH + PWR_B_PATH + tuple(POWER[n][1] for n in POCKETS):  # no test pads in the bottom
        # current paths (16-12: TP401 sat in ISO_GND_RS, boxed in by its track keep-out: 12V_ISO did not route)
        pk.block(rect, bottom=True)

    def attractor(ref):
        if ref in SPOTS:
            return SPOTS[ref]
        if ref in near:
            a, pad = near[ref]
            return LY.pad_xy(fps[a], pad) if a in placed else None
        pts = [
            LY.pad_xy(fps[r], pin)
            for net in part[ref].pins.values()
            if net and net not in BIG
            for r, pin in nets[net]
            if r != ref and r in placed
        ]
        if not pts:
            return None
        return sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)

    def area(ref):
        x0, y0, x1, y1 = LY.crt_box(fps[ref])
        return (x1 - x0) * (y1 - y0)

    top = sorted((r for r in part if r not in placed and not r.startswith("TP")), key=lambda r: -area(r))
    region = (EDGE, EDGE, W - EDGE, L - EDGE)
    satellites = {}  # anchor -> parts that belong at one of its pads (decoupling, gate/series resistors)
    for ref, (anchor, _) in near.items():
        satellites.setdefault(anchor, []).append(ref)

    def put(ref):
        pk.place(fps[ref], attractor(ref) or (W / 2, 42.0), [region], rmax=60.0)
        placed.add(ref)
        for sat in sorted(satellites.get(ref, ()), key=lambda r: -area(r)):  # 16-12: before the space fills up
            if sat not in placed:
                put(sat)

    first = ("Q101", "RS101")  # gate loop, then Kelvin/INA: before the J701 satellites take the space (16-12)
    for ref in first + tuple(SPOTS) + tuple(sorted(placed - set(first))):  # sorted: set order is not reproducible
        if ref in SPOTS:
            put(ref)
        for sat in sorted(satellites.get(ref, ()), key=lambda r: -area(r)):
            if sat not in placed and not sat.startswith("TP"):
                put(sat)
    for ref in top:  # largest first, so the small parts fill the gaps (no deferral: it fragments the space)
        if ref not in placed:
            put(ref)
    strips = [
        (EDGE, BODY_ZONE[0], STACK_TP_EDGE + 0.5, BODY_ZONE[1]),
        (W - STACK_TP_EDGE - 0.5, BODY_ZONE[0], W - EDGE, BODY_ZONE[1]),
    ]  # pad centre <= 3 mm from the edge
    for ref in STACK_TPS:
        place_bottom(pk, fps[ref], attractor(ref) or (W / 2, 42.0), strips)
        placed.add(ref)
    bottom_region = (EDGE, BODY_ZONE[0], W - EDGE, BODY_ZONE[1])
    for ref in sorted(r for r in part if r.startswith("TP") and r not in STACK_TPS):
        t = attractor(ref) or (W / 2, 42.0)
        place_bottom(pk, fps[ref], t, [bottom_region])
    return pk


def place_bottom(pk, fp, target, regions, step=0.25, rmax=60.0):
    """Packer.place for the bottom side (test pads): nearest free spot to target."""
    LY.at(fp, 0, 0, 0, True)
    x0, y0, x1, y1 = LY.crt_box(fp)
    for ring in range(int(rmax / step)):
        r = ring * step
        best = None
        for k in range(max(1, 8 * ring)):
            a = 2 * math.pi * k / max(1, 8 * ring)
            x, y = round((target[0] + r * math.cos(a)) * 4) / 4, round((target[1] + r * math.sin(a)) * 4) / 4
            box = (x + x0, y + y0, x + x1, y + y1)
            if pk.free(box, regions, bottom=True):
                d = math.hypot(x - target[0], y - target[1])
                if best is None or d < best[0]:
                    best = (d, x, y, box)
        if best:
            _, x, y, box = best
            LY.at(fp, x, y, 0, True)
            pk.block(box, bottom=True)
            return
    raise SystemExit(f"no room on the bottom for {fp.GetReference()}")


def holes(board):
    for i, (hx, hy) in enumerate(HOLES, 1):
        _hole(board, f"H{i}", "MountingHole_3.2mm_M3", "M3 nylon standoff", hx, hy)
    for i, (hx, hy) in enumerate(ACCESS, 1):
        _hole(board, f"H{10 + i}", "MountingHole_4.3mm_M4", "access lip screw (CHASSIS)", hx, hy)
    for hx, hy in HOLES + ACCESS:  # RA-001 R1: no copper within r 4 mm on any layer
        n = 24
        pts = [
            (hx + RING_R * math.cos(2 * math.pi * k / n), hy + RING_R * math.sin(2 * math.pi * k / n)) for k in range(n)
        ]
        z = CU.zone(board, None, pts, LAYERS, 0, name="R1_RING")
        z.SetIsRuleArea(True)
        for setter in (z.SetDoNotAllowTracks, z.SetDoNotAllowVias, z.SetDoNotAllowZoneFills):
            setter(True)
        z.SetDoNotAllowPads(False)  # the NPTH hole itself; parts are kept out by the placer
        z.SetDoNotAllowFootprints(False)


def _hole(board, ref, name, value, x, y):
    fp = pcbnew.FootprintLoad(str(LY.LIBROOT / "MountingHole.pretty"), name)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetAttributes(
        fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES
    )
    fp.Reference().SetLayer(pcbnew.F_Fab)
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd) and g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            g.SetEnd(g.GetCenter() + pcbnew.VECTOR2I_MM(C.HOLE_KEEPOUT, 0))
    fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
    board.Add(fp)


def pours(board):
    for i, (name, (net, rect, layers)) in enumerate(POWER.items()):
        CU.zone(board, net, CU.box(rect), layers, 10 + i, clearance=0.3, name=name)
    CU.zone(board, "ISO_AGND", CU.box((ZI, ZI, W - ZI, L - ZI)), (pcbnew.In1_Cu,), 1, clearance=0.3, full=False)


def stitch(board, pitch=1.6, via=0.8, drill=0.4):
    """Through vias in every power pour that has top copper: current and heat from the SMD pads (Q101/Q102 tabs,
    sources, RS101, D101) into the inner and bottom layers; PWR_B reaches J102 only this way (L3/L4 channel)."""
    pads, vv, tt = CU._items(board)
    rings = HOLES + ACCESS
    n = 0
    for net, (x0, y0, x1, y1), layers in POWER.values():
        if pcbnew.F_Cu not in layers or len(layers) < 2:
            continue
        ni = CU.findnet(board, net)
        y = y0 + 0.9
        while y <= y1 - 0.9:
            x = x0 + 0.9
            while x <= x1 - 0.9:
                ok = all(math.hypot(x - hx, y - hy) > RING_R + via / 2 + 0.3 for hx, hy in rings)
                for p in pads if ok else ():
                    bb = p.GetBoundingBox()
                    m = via / 2 + (0.15 if p.GetNetname() == ni.GetNetname() else 0.35)
                    if (pcbnew.ToMM(bb.GetLeft()) - m < x < pcbnew.ToMM(bb.GetRight()) + m
                            and pcbnew.ToMM(bb.GetTop()) - m < y < pcbnew.ToMM(bb.GetBottom()) + m):  # fmt: skip
                        ok = False
                        break
                if ok and CU._clear(board, x, y, via / 2 + 0.06, ni.GetNetname(), [], vv, tt):  # Power 0.3
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(pcbnew.VECTOR2I_MM(x, y))
                    v.SetWidth(pcbnew.FromMM(via))
                    v.SetDrill(pcbnew.FromMM(drill))
                    v.SetNet(ni)
                    v.SetIsFree(True)
                    board.Add(v)
                    vv.append((x, y, via / 2))
                    n += 1
                x += pitch
            y += pitch
    return n


def fanout(board, net="ISO_AGND", via=VIA[0], drill=VIA[1]):
    """Via + short track from every SMD pad of the L2 plane net down to the plane (RC1 copper_rev_a.fanout)."""
    no_plane = [rect for _, rect, layers in POWER.values() if pcbnew.In1_Cu in layers]
    rings = HOLES + ACCESS
    n, missing = 0, []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname().split("/")[-1] != net or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            if not pad.IsOnLayer(pcbnew.F_Cu):
                continue
            pads, vias, tracks = CU._items(board)
            px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            full = pad.GetNetname()
            others = [q for q in pads if q.GetNetname() != full]
            done = False
            for d in (0.8, 0.95, 1.1, 1.3, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0):
                for k in range(24):
                    a = 2 * math.pi * k / 24
                    x, y = round(px + d * math.cos(a), 2), round(py + d * math.sin(a), 2)
                    if not (1.0 < x < W - 1.0 and 1.0 < y < L - 1.0):
                        continue
                    if any(CU._in_rect(x, y, rect, 0.6) for rect in no_plane):
                        continue
                    if any(math.hypot(x - hx, y - hy) < RING_R + 0.6 for hx, hy in rings):
                        continue
                    if not CU._clear(board, x, y, via / 2, full, pads, vias, tracks):
                        continue
                    if not all(
                        CU._clear(board, px + (x - px) * f, py + (y - py) * f, 0.15, full, others, [], [])
                        for f in (0.35, 0.5, 0.7, 0.85)
                    ):
                        continue
                    v = pcbnew.PCB_VIA(board)
                    v.SetPosition(pcbnew.VECTOR2I_MM(x, y))
                    v.SetWidth(pcbnew.FromMM(via))
                    v.SetDrill(pcbnew.FromMM(drill))
                    v.SetNet(pad.GetNet())
                    board.Add(v)
                    t = pcbnew.PCB_TRACK(board)
                    t.SetStart(pad.GetPosition())
                    t.SetEnd(pcbnew.VECTOR2I_MM(x, y))
                    t.SetWidth(pcbnew.FromMM(0.3))
                    t.SetLayer(pcbnew.F_Cu)
                    t.SetNet(pad.GetNet())
                    board.Add(t)
                    n, done = n + 1, True
                    break
                if done:
                    break
            if not done:
                missing.append(f"{fp.GetReference()}.{pad.GetNumber()}")
    return n, missing


THERMAL_POCKETS = {"Q101": "RES_LO_POCKET", "Q102": "PWR_B_POCKET"}  # drain copper under each FET tab


def thermal_window(board, ref):
    """CA-33 (HW-014 §4): B.Mask opening under a FET for an isolating gap pad to the fins. FET courtyard inside the fin
    reservation and inside its drain pocket, 0.5 mm in from both: one net per opening (no mask bridge)."""
    fz, pk = S.FIN_ZONE, POWER[THERMAL_POCKETS[ref]][1]
    x0, y0, x1, y1 = LY.crt_box(board.FindFootprintByReference(ref))
    return (
        max(x0, fz[0] + 0.5, pk[0] + 0.5),
        max(y0, fz[1] + 0.5, pk[1] + 0.5),
        min(x1, fz[2] - 0.5, pk[2] - 0.5),
        min(y1, fz[3] - 0.5, pk[3] - 0.5),
    )


def thermal_windows(board):
    for ref in THERMAL_POCKETS:
        r = thermal_window(board, ref)
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(pcbnew.VECTOR2I_MM(r[0], r[1]))
        s.SetEnd(pcbnew.VECTOR2I_MM(r[2], r[3]))
        s.SetFilled(True)
        s.SetLayer(pcbnew.B_Mask)
        s.SetWidth(0)
        board.Add(s)
        z = CU.zone(board, None, CU.box(r), (pcbnew.B_Cu,), 0, name="CA33_NO_TRACKS")  # exposed: pocket pour only
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        for setter in (z.SetDoNotAllowVias, z.SetDoNotAllowZoneFills, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
            setter(False)


def _keepout(board, rect, layers, name):
    z = CU.zone(board, None, CU.box(rect), layers, 0, name=name)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    for setter in (z.SetDoNotAllowVias, z.SetDoNotAllowZoneFills, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
        setter(False)


def current_paths(board):
    """Track keep-outs over the 28 A paths: B.Cu PWR_A and PWR_B, In2/B of the pockets, F.Cu source links."""
    for r in PWR_A_PATH:
        _keepout(board, r, (pcbnew.B_Cu,), "PATH_PWR_A")
    for r in PWR_B_PATH:
        _keepout(board, r, (pcbnew.B_Cu,), "PATH_PWR_B")
    for name in POCKETS:
        _keepout(board, POWER[name][1], (pcbnew.In2_Cu, pcbnew.B_Cu), f"PATH_{name}")
    for name in POCKETS[:4] + ("ISO_GND_RS",):  # F.Cu too, 1 mm in from the edge so the own tap stubs (0.6 in)
        # still enter. ISO_GND_RS: 16-12 freerouting cut the RS101 return in two on F.Cu (V_A_ADC through the pour)
        x0, y0, x1, y1 = POWER[name][1]
        _keepout(board, (x0 + 1.0, y0 + 1.0, x1 - 1.0, y1 - 1.0), (pcbnew.F_Cu,), f"PATH_{name}_F")
    for r in SOURCE_LINKS:
        _keepout(board, r, (pcbnew.F_Cu,), "PATH_SOURCE_LINK")


def _pad(board, ref, num):
    return next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)


def _xy(item):
    return pcbnew.ToMM(item.GetPosition().x), pcbnew.ToMM(item.GetPosition().y)


def _track(board, net, layer, pts, w):
    ni = CU.findnet(board, net) if isinstance(net, str) else net
    for a, b in zip(pts, pts[1:], strict=False):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I_MM(*a))
        t.SetEnd(pcbnew.VECTOR2I_MM(*b))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(layer)
        t.SetNet(ni)
        t.SetLocked(True)
        board.Add(t)


def _via(board, net, xy):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I_MM(*xy))
    v.SetWidth(pcbnew.FromMM(VIA[0]))
    v.SetDrill(pcbnew.FromMM(VIA[1]))
    v.SetNet(CU.findnet(board, net) if isinstance(net, str) else net)
    v.SetLocked(True)
    board.Add(v)


def _segment_clear(board, net, a, b, w, others, gap=0.2):
    """No foreign F.Cu pad and no track keep-out within w/2 + gap of the segment a-b (sampled every 0.1 mm)."""
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1))
    m = w / 2 + gap
    for k in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n
        for x0, y0, x1, y1 in others:
            if x0 - m < x < x1 + m and y0 - m < y < y1 + m:
                return False
    return True


def tap_target(board, ref, pad, targets, w=0.3, inset=0.6):
    """Shortest clear straight stub from a tap pad into the first reachable target: a power zone rect (inset), a
    tower pad, or a (ref, pad) of the same net that is already tapped."""
    p = _pad(board, ref, pad)
    a = _xy(p)
    net = p.GetNetname()
    others = _obstacles(board, net)
    for target in targets:
        for b in sorted(_candidates(board, target, inset), key=lambda c: math.hypot(c[0] - a[0], c[1] - a[1])):
            if _segment_clear(board, net, a, b, w, others):
                return a, (round(b[0], 3), round(b[1], 3))
    raise SystemExit(f"no clear tap stub for {ref}.{pad} -> {targets}")


def _obstacles(board, net):
    """F.Cu bounding boxes of foreign pads and tracks, plus the source links."""
    others = []
    for fp in board.GetFootprints():
        for q in fp.Pads():
            if q.GetNetname() != net and q.IsOnLayer(pcbnew.F_Cu):
                bb = q.GetBoundingBox()
                others.append(tuple(pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())))
    others += [r for r in SOURCE_LINKS]
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetLayer() == pcbnew.F_Cu and t.GetNetname() != net:
            h = pcbnew.ToMM(t.GetWidth()) / 2
            xs = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetEnd().x))
            ys = (pcbnew.ToMM(t.GetStart().y), pcbnew.ToMM(t.GetEnd().y))
            others.append((min(xs) - h, min(ys) - h, max(xs) + h, max(ys) + h))  # bbox: exact for straight runs
    return others


def kelvin_pair(board, w=0.25):
    """SHUNT_KP/KN from the exit above the shunt to their filter resistor (R201/R202) as one L each, F.Cu, locked:
    the Kelvin pair is not left to freerouting (16-12: SHUNT_KN stayed open in most placement variants)."""
    for num, (ex, ey) in KELVIN.items():
        net = _pad(board, "RS101", num).GetNetname()
        t = next(
            q for q in board.GetPads() if q.GetNetname() == net and q.GetParentFootprint().GetReference() != "RS101"
        )
        tx, ty = _xy(t)
        others = _obstacles(board, net)
        for path in ([(ex, ey), (tx, ey), (tx, ty)], [(ex, ey), (ex, ty), (tx, ty)]):
            if all(_segment_clear(board, net, a, b, w, others) for a, b in zip(path, path[1:], strict=False)):
                _track(board, net, pcbnew.F_Cu, path, w)
                break
        else:
            print(f"kelvin_pair: no clear L for {net}, left to the router")


def _candidates(board, target, inset):
    if isinstance(target, tuple):
        return [_xy(_pad(board, *target))]
    if target in TOWERS:
        cx, cy = _xy(_pad(board, target, "1"))
        r = pcbnew.ToMM(_pad(board, target, "1").GetSize(pcbnew.F_Cu).x) / 2 - inset
        cands = [(cx + r * math.cos(t * math.pi / 36), cy + r * math.sin(t * math.pi / 36)) for t in range(72)]
    else:
        x0, y0, x1, y1 = POWER[target][1]
        xs = [x0 + inset + 0.25 * i for i in range(int((x1 - x0 - 2 * inset) / 0.25) + 1)]
        ys = [y0 + inset + 0.25 * i for i in range(int((y1 - y0 - 2 * inset) / 0.25) + 1)]
        cands = [(x, y0 + inset) for x in xs] + [(x, y1 - inset) for x in xs]
        cands += [(x0 + inset, y) for y in ys] + [(x1 - inset, y) for y in ys]
    return cands


def preroute(board):
    """Locked copper laid down before freerouting (HW-015 §2): gate trunk, Kelvin exits, power taps, snubber."""
    g = _pad(board, "Q101", "1").GetNet()
    (q1x, gy), (q2x, _) = _xy(_pad(board, "Q101", "1")), _xy(_pad(board, "Q102", "1"))
    vg, vq2 = (GATE_X, gy), (q2x + 1.0, gy)
    _track(board, g, pcbnew.F_Cu, [(q1x, gy), vg], 0.4)  # Q101 gate out of the ISO_GND pour into the corridor
    _track(board, g, pcbnew.F_Cu, [vg, _xy(_pad(board, "R103", "1"))], 0.4)
    _track(board, g, pcbnew.F_Cu, [(q2x, gy), vq2], 0.4)  # Q102 gate out of the SRC_B pour (J102 blocks the side)
    _via(board, g, vg)
    _via(board, g, vq2)
    _via(board, g, (GATE_X, GATE_Y0))
    _track(board, g, pcbnew.F_Cu, [_xy(_pad(board, "DZ101", "1")), (GATE_X, GATE_Y0)], 0.4)
    _track(board, g, pcbnew.In2_Cu, [(GATE_X, GATE_Y0), vg, vq2], 0.4)
    for num, (ex, ey) in KELVIN.items():
        p = _pad(board, "RS101", num)
        px, py = _xy(p)
        _track(board, p.GetNet(), pcbnew.F_Cu, [(px, py), (ex, py), (ex, ey)], 0.25)
    kelvin_pair(board)
    for ref, num, targets in TAPS:
        a, b = tap_target(board, ref, num, targets)
        _track(board, _pad(board, ref, num).GetNet(), pcbnew.F_Cu, [a, b], 0.3)
        if ref == "R103":  # the gate escape cuts this corner of the ISO_GND pour off on F.Cu: via to the inner layers
            _via(board, _pad(board, ref, num).GetNet(), b)
    s = _pad(board, "C103", "1")
    _track(board, s.GetNet(), pcbnew.F_Cu, [_xy(s), _xy(_pad(board, "R104", "2"))], 0.4)


def fix_router_vias(board, ring=0.125, drill_min=0.2):
    """Freerouting places 0.45/0.3 vias (ring 0.075 < JLCPCB 0.1): shrink the drill, keep the pad."""
    n = 0
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            d, h = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)), pcbnew.ToMM(t.GetDrillValue())
            if (d - h) / 2 < ring - 1e-6:
                t.SetDrill(pcbnew.FromMM(max(drill_min, d - 2 * ring)))
                n += 1
    return n


def edge_keepout(board, w=0.55):
    """Freerouting ignores the 0.3 mm copper-to-edge rule: no tracks or vias within w of the outline."""
    for rect in ((0, 0, W, w), (0, L - w, W, L), (0, 0, w, L), (W - w, 0, W, L)):
        z = CU.zone(board, None, CU.box(rect), LAYERS, 0, name="EDGE_KEEPOUT")
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        for setter in (z.SetDoNotAllowZoneFills, z.SetDoNotAllowPads, z.SetDoNotAllowFootprints):
            setter(False)


def late_pours(board):
    for layer in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        z = CU.zone(board, "ISO_DGND", CU.box((ZI, ZI, W - ZI, L - ZI)), (layer,), 1, clearance=0.3, full=False)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)  # logic ground, small pads: no starved thermals


def labels(board):
    def t(layer, s, x, y, size=1.0, mirror=False):
        tx = pcbnew.PCB_TEXT(board)
        tx.SetText(s)
        tx.SetLayer(layer)
        tx.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        tx.SetTextSize(pcbnew.VECTOR2I_MM(size, size))
        tx.SetTextThickness(pcbnew.FromMM(0.15 * size))
        tx.SetMirrored(mirror)
        board.Add(tx)

    b = pcbnew.B_SilkS
    # A-end platform strip between H1/H2 and below J103/J105 (the B end now carries tower L, HW-013 §9)
    t(b, "LC200 RC2 power", W / 2, 8.8, 1.0, True)
    t(b, "NOT FOR SERIES PRODUCTION", W / 2, 10.6, 0.8, True)
    t(b, "TP401 12V: ALLEEN ZWEVEND", W / 2, 12.2, 0.8, True)  # HW-008 rule 6: injection point, no cell power
    t(b, "CA-33: blank Cu, alleen isolerende gap pad", W / 2, 13.8, 0.8, True)


def finish(board, passes):
    """Route the placed board (freerouting) and pour the late planes; returns the board."""
    ns = board.GetDesignSettings().m_NetSettings
    classes = [ns.GetDefaultNetclass()] + [ns.GetNetClassByName(n) for n in NETCLASSES]
    rules = [nc.GetClearance() for nc in classes]
    for nc, cl in zip(classes, rules, strict=True):  # 16-12: freerouting rounds pads, 0.131..0.146 vs 0.15
        nc.SetClearance(cl + pcbnew.FromMM(ROUTE_MARGIN))
    ns.RecomputeEffectiveNetclasses()
    C.route(board, passes)
    for nc, cl in zip(classes, rules, strict=True):
        nc.SetClearance(cl)
    ns.RecomputeEffectiveNetclasses()
    print(f"fixed {fix_router_vias(board)} router vias")
    print(f"widened {C.widen_necks(board)} neck-downs")
    late_pours(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    print(f"removed {remove_dangling_vias(board)} dangling vias")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    return board


def main(passes: int = 30):
    C.OUT, C.PROJECT, C.PCB = OUT, PROJECT, PCB  # reuse the controller loaders for this project
    design = R.boards()[0]
    board = C.board_new()
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    board.SetCopperLayerCount(4)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)  # ISO_AGND plane: freerouting must not cut it with signals
    ds.m_ViasMinSize = pcbnew.FromMM(VIA[0])
    ds.m_MinThroughDrill = pcbnew.FromMM(0.2)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(EDGE_CLEARANCE)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetViaDiameter(pcbnew.FromMM(VIA[0]))
    nc.SetViaDrill(pcbnew.FromMM(VIA[1]))
    fps = C.load_parts(board, design)
    place_all(design, fps)
    holes(board)
    thermal_windows(board)
    edge_keepout(board)
    C.W = W
    C.outline(board)
    labels(board)
    C.NETCLASSES, C.VIA = NETCLASSES, VIA  # one via padstack: freerouting picks the smallest, KiCad the class drill
    C.netclasses(board)
    ns = board.GetDesignSettings().m_NetSettings
    ns.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.15))  # U502/U503 0.5 mm pitch; JLCPCB min 0.1 (VERIFY)
    ns.GetDefaultNetclass().SetTrackWidth(pcbnew.FromMM(0.2))  # signals (mA): room in the dense field; JLCPCB min 0.09
    ns.RecomputeEffectiveNetclasses()
    current_paths(board)
    preroute(board)
    pours(board)
    print(f"{stitch(board)} stitching vias")
    nf, miss = fanout(board)
    print(f"fanout ISO_AGND: {nf} vias, no room: {miss}")
    board.BuildConnectivity()  # a new board has none: island removal would drop every power pour
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I_MM(0, L))
    board.Save(str(PCB))
    if passes:
        board = finish(pcbnew.LoadBoard(str(PCB)), passes)
        board.Save(str(PCB))
    print(f"{len(fps)} footprints on {W} x {L} mm")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
