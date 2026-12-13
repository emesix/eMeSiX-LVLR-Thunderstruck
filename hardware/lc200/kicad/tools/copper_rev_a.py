#!/usr/bin/env python3
"""LC200 rev. A copper setup on the placed board (system python, needs pcbnew).

Net classes, power pours on all four layers, ground planes per domain on In1/In2, the SYS <-> cell barrier as a
rule area, stitching vias in the power pours and the CA-33 thermal reservation (bottom solder-mask opening under the
FETs for an electrically isolating gap pad to the clamp housing). Run after layout_rev_a.py, before routing.
"""

import sys
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).parent))
import layout_rev_a as LY  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)

NETCLASSES = {  # name: (track mm, clearance mm, nets)
    "Power": (1.0, 0.3, ("PWR_A", "RES_LO", "PWR_B", "SRC_B", "ISO_GND")),
    "Bus": (0.6, 0.2, ("AUX24",)),  # branch to F401 only; the daisy trunk is hand-routed (aux24_trunk)
    "Supply": (
        0.4,
        0.15,
        (
            "SYS_GND",
            "AUX24_MOD",
            "12V_ISO",
            "3V3_ISO",
            "3V3A",
            "3V3_SYS",
            "ISO_DGND",
            "ISO_AGND",
            "ISO_DRV_GND",
            "LDOP_IN1",
        )
        + ("LDOP_IN2", "LDOP_IN3", "LDOP_IN", "GATE", "GATE_H", "GATE_L"),
    ),
    "Kelvin": (0.25, 0.15, ("SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N")),
}
THERMAL_WINDOWS = ((9.6, LY.YQ - 1.6, 20.4, LY.YQ + 7.6), (21.6, LY.YQ - 1.6, 32.4, LY.YQ + 7.6))  # B.Mask opening


def findnet(board, short):
    for name, ni in board.GetNetsByName().items():
        if str(name).split("/")[-1] == short:
            return ni
    raise KeyError(short)


def netclasses(board):
    ns = board.GetDesignSettings().m_NetSettings
    for name, (tw, cl, nets) in NETCLASSES.items():
        nc = pcbnew.NETCLASS(name)
        nc.SetTrackWidth(pcbnew.FromMM(tw))
        nc.SetClearance(pcbnew.FromMM(cl))
        nc.SetViaDiameter(pcbnew.FromMM(0.8 if name == "Power" else 0.6))
        nc.SetViaDrill(pcbnew.FromMM(0.4 if name == "Power" else 0.3))
        ns.SetNetclass(name, nc)
        for n in nets:
            ns.SetNetclassPatternAssignment(n, name)
            ns.SetNetclassPatternAssignment(f"*/{n}", name)
    ns.RecomputeEffectiveNetclasses()
    board.SynchronizeNetsAndNetClasses(True)


def zone(board, net, pts, layers, priority, clearance=0.3, min_w=0.25, full=True, name=""):
    z = pcbnew.ZONE(board)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    if net:
        z.SetNet(findnet(board, net))
    z.SetZoneName(name or net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(pcbnew.FromMM(clearance))
    z.SetMinThickness(pcbnew.FromMM(min_w))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if full else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.3))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)
    return z


def box(r):
    x0, y0, x1, y1 = r
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def barrier(board):
    b, g = LY.BARRIER_Y, LY.BARRIER_GAP / 2
    n0, n1 = LY.PS401_X - 1.9, LY.PS401_X + 1.9  # notch: PS401 pins 2/3 sit in the band; its own pin pitch rules there
    pts = [(0, b - g), (n0, b - g), (n0, b - 0.3), (n1, b - 0.3), (n1, b - g), (LY.W, b - g)]
    pts += [(LY.W, b + g), (n1, b + g), (n1, b + 0.3), (n0, b + 0.3), (n0, b + g), (0, b + g)]
    z = zone(board, None, pts, CU, 0, name="BARRIER")
    z.SetIsRuleArea(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)


def pours(board):
    for net, r in LY.POWER_RECTS.items():
        zone(board, net, box(r), CU, 10, clearance=0.3)
    zone(board, "PWR_A", box(LY.ISLAND), CU, 10, clearance=0.3)
    b = LY.BARRIER_Y + LY.BARRIER_GAP / 2
    cell = box((0.4, b, LY.W - 0.4, LY.L - 0.4))
    sysr = box((0.4, 0.4, LY.W - 0.4, LY.BARRIER_Y - LY.BARRIER_GAP / 2))
    zone(board, "ISO_AGND", cell, (pcbnew.In1_Cu,), 1, clearance=0.25, full=False)
    zone(board, "SYS_GND", sysr, (pcbnew.In1_Cu,), 1, clearance=0.25, full=False)


def late_pours(board):
    """After routing: ISO_DGND and SYS_GND fill the free space on In2 (In2 is a routing layer)."""
    b = LY.BARRIER_Y + LY.BARRIER_GAP / 2
    zone(board, "ISO_DGND", box((0.4, b, LY.W - 0.4, LY.L - 0.4)), (pcbnew.In2_Cu,), 1, clearance=0.25)
    zone(
        board,
        "SYS_GND",
        box((0.4, 0.4, LY.W - 0.4, LY.BARRIER_Y - LY.BARRIER_GAP / 2)),
        (pcbnew.In2_Cu,),
        1,
        clearance=0.25,
    )


def _clear(board, x, y, r, net, pads, vias, tracks, allow_same_tht=False):
    """True if a disc of radius r at (x, y) keeps clearance to every pad, via and track."""
    for p in pads:
        bb = p.GetBoundingBox()
        same = p.GetNetname() == net
        m = r + (0.1 if same else 0.25)
        if same and allow_same_tht and not p.IsOnLayer(pcbnew.F_Paste):
            continue
        if (
            pcbnew.ToMM(bb.GetLeft()) - m < x < pcbnew.ToMM(bb.GetRight()) + m
            and pcbnew.ToMM(bb.GetTop()) - m < y < pcbnew.ToMM(bb.GetBottom()) + m
        ):
            return False
    for vx, vy, vr in vias:
        if (vx - x) ** 2 + (vy - y) ** 2 < (vr + r + 0.25) ** 2:
            return False
    for (ax, ay), (bx, by), w in tracks:
        dx, dy = bx - ax, by - ay
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        px, py = ax + t * dx, ay + t * dy
        if (px - x) ** 2 + (py - y) ** 2 < (w / 2 + r + 0.25) ** 2:
            return False
    return True


def _items(board):
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    vias, tracks = [], []
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            vias.append(
                (
                    pcbnew.ToMM(t.GetPosition().x),
                    pcbnew.ToMM(t.GetPosition().y),
                    pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2,
                )
            )
        else:
            a, b = t.GetStart(), t.GetEnd()
            tracks.append(
                ((pcbnew.ToMM(a.x), pcbnew.ToMM(a.y)), (pcbnew.ToMM(b.x), pcbnew.ToMM(b.y)), pcbnew.ToMM(t.GetWidth()))
            )
    return pads, vias, tracks


def _in_rect(x, y, r, m=0.0):
    return r[0] - m <= x <= r[2] + m and r[1] - m <= y <= r[3] + m


PLANE_NETS = ("SYS_GND", "ISO_AGND")


def fanout(board, via=0.6, drill=0.3):
    """Via + short track from every SMD pad of a plane net down to its In1/In2 plane (pre-routing fanout)."""
    import math

    n, missing = 0, []
    holes = [(LY.HOLES[i][0], LY.HOLES[i][1]) for i in range(len(LY.HOLES))]
    forbidden = list(LY.POWER_RECTS.values()) + [LY.ISLAND]
    b = LY.BARRIER_Y
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            net = pad.GetNetname().split("/")[-1]
            if net not in PLANE_NETS or pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            pads, vias, tracks = _items(board)
            px, py = pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)
            full = pad.GetNetname()
            done = False
            for d in (1.0, 1.3, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0):
                for k in range(24):
                    a = 2 * math.pi * k / 24
                    x, y = round(px + d * math.cos(a), 2), round(py + d * math.sin(a), 2)
                    if not (1.0 < x < LY.W - 1.0 and 1.0 < y < LY.L - 1.0):
                        continue
                    if abs(y - b) < LY.BARRIER_GAP / 2 + 0.6 or any(_in_rect(x, y, r, 0.6) for r in forbidden):
                        continue
                    if any((x - hx) ** 2 + (y - hy) ** 2 < 3.6**2 for hx, hy in holes):
                        continue
                    if (net == "SYS_GND") != (y < b):
                        continue
                    if not _clear(board, x, y, via / 2, full, pads, vias, tracks):
                        continue
                    # the neck from the pad edge to the via must clear other-net pads too
                    ok = all(
                        _clear(
                            board,
                            px + (x - px) * f,
                            py + (y - py) * f,
                            0.15,
                            full,
                            [q for q in pads if q.GetNetname() != full],
                            [],
                            [],
                        )
                        for f in (0.35, 0.5, 0.7, 0.85)
                    )
                    if not ok:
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
                    n += 1
                    done = True
                    break
                if done:
                    break
            if not done:
                missing.append(f"{fp.GetReference()}.{pad.GetNumber()}")
    return n, missing


def stitching(board, pitch=1.6, via=0.6, drill=0.3):
    pads = [p for fp in board.GetFootprints() for p in fp.Pads()]
    holes = [(pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)) for fp in board.GetFootprints()]
    n = 0
    rects = dict(LY.POWER_RECTS, PWR_A=LY.ISLAND)
    _, vv, tt = _items(board)
    for net, (x0, y0, x1, y1) in rects.items():
        ni = findnet(board, net)
        y = y0 + 0.8
        while y <= y1 - 0.8:
            x = x0 + 0.8
            while x <= x1 - 0.8:
                ok = True
                for p in pads:
                    bb = p.GetBoundingBox()
                    m = via / 2 + (0.3 if p.GetNetname() != ni.GetNetname() else 0.15)
                    if (
                        pcbnew.ToMM(bb.GetLeft()) - m < x < pcbnew.ToMM(bb.GetRight()) + m
                        and pcbnew.ToMM(bb.GetTop()) - m < y < pcbnew.ToMM(bb.GetBottom()) + m
                    ):
                        ok = False
                        break
                if ok:
                    ok = _clear(board, x, y, via / 2, ni.GetNetname(), [], vv, tt)
                if ok and any(
                    fp.GetReference().startswith("H") and abs(hx - x) < 3.5 and abs(hy - y) < 3.5
                    for fp, (hx, hy) in zip(board.GetFootprints(), holes, strict=True)
                ):
                    ok = False
                if ok:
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


def thermal_reservation(board):
    for r in THERMAL_WINDOWS:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(pcbnew.VECTOR2I_MM(r[0], r[1]))
        s.SetEnd(pcbnew.VECTOR2I_MM(r[2], r[3]))
        s.SetFilled(True)
        s.SetLayer(pcbnew.B_Mask)
        s.SetWidth(0)
        board.Add(s)
    t = pcbnew.PCB_TEXT(board)
    t.SetText("CA-33: exposed Cu - isolating gap pad only")
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    t.SetPosition(pcbnew.VECTOR2I_MM(21.0, LY.YQ - 3.2))
    t.SetTextSize(pcbnew.VECTOR2I_MM(0.8, 0.8))
    t.SetTextThickness(pcbnew.FromMM(0.12))
    board.Add(t)


DRU = """(version 1)
# Kelvin taps of RS101 sit on the inner edge of the power pads (net-tie pad groups 1,3 and 2,4, Isabellenhuette
# Kelvin layout). Only the tap track against its own power pad, inside the shunt courtyard, is exempt.
(rule "kelvin_tap_kp"
  (constraint clearance (min 0mm))
  (condition "A.NetName == 'SHUNT_KP' && B.Type == 'Pad' && B.NetName == 'ISO_GND' && A.intersectsCourtyard('RS101')"))
(rule "kelvin_tap_kn"
  (constraint clearance (min 0mm))
  (condition "A.NetName == 'SHUNT_KN' && B.Type == 'Pad' && B.NetName == 'SRC_B' && A.intersectsCourtyard('RS101')"))
"""


def track(board, net, pts, w, layer=pcbnew.F_Cu):
    for a, b in zip(pts, pts[1:], strict=False):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I_MM(*a))
        t.SetEnd(pcbnew.VECTOR2I_MM(*b))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(layer)
        t.SetNet(findnet(board, net))
        t.SetLocked(True)
        board.Add(t)


def kelvin_stubs(board):
    """Hand-routed Kelvin pair RS101 -> R201/R202 -> C201 -> U201, and the Q101 gate out of the shunt pad gap.

    The Q101 gate lead sits between the Kelvin taps (TOLL pin 1 at the inner end of the lead row): it leaves the gap
    in the middle, away from both taps, and continues on In2 (review item: I_FAST ringing at switch-off).
    """

    def pad(ref, num):
        p = next(p for p in board.FindFootprintByReference(ref).Pads() if p.GetNumber() == num)
        return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)

    kp, kn = pad("RS101", "3"), pad("RS101", "4")
    r1a, r1b, r2a, r2b = pad("R201", "1"), pad("R201", "2"), pad("R202", "1"), pad("R202", "2")
    c1, c2, inp, inn = pad("C201", "1"), pad("C201", "2"), pad("U201", "3"), pad("U201", "4")
    track(board, "SHUNT_KP", [kp, (r1a[0], kp[1]), r1a], 0.25)
    track(board, "SHUNT_KN", [kn, (r2a[0], kn[1]), r2a], 0.25)
    track(board, "INA_P", [r1b, (r1b[0], c1[1]), c1, (inp[0], c1[1] - 0.7), inp], 0.25)
    track(board, "INA_N", [r2b, (r2b[0], c2[1]), c2, (inn[0], c2[1] - 0.7), inn], 0.25)
    g = pad("Q101", "1")
    gx = (kp[0] + kn[0]) / 2 - 1.0
    top = (gx, r1a[1] + 1.4)
    track(board, "GATE", [(g[0], g[1] - 1.0), (gx, g[1] - 1.0 - abs(gx - g[0])), top], 0.4)
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I_MM(*top))
    v.SetWidth(pcbnew.FromMM(0.6))
    v.SetDrill(pcbnew.FromMM(0.3))
    v.SetNet(findnet(board, "GATE"))
    v.SetLocked(True)
    board.Add(v)
    track(board, "GATE", [g, (g[0], g[1] - 1.0)], 0.4)


def keepouts(board):
    """No foreign tracks inside the power pours (inset so pour-net tracks can still reach the rim)."""
    rects = dict(LY.POWER_RECTS, PWR_A=LY.ISLAND)
    for net, (x0, y0, x1, y1) in rects.items():
        r = [x0 + 1.0, y0 + 1.0, x1 - 1.0, y1 - 1.0]
        if net == "SRC_B":
            r[0] = max(r[0], 24.6)  # the KN tap leaves pad 2 here
        if net == "ISO_GND":
            r[2] = min(r[2], 17.4)  # the KP tap leaves pad 1 here
        z = zone(board, None, box(r), CU, 0, name=f"KEEPOUT_{net}")
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)


AUX24_TRUNK_W = 1.5  # mm, B.Cu: >= IPC-2221 width for 3 A (header pin rating, O-15) at 10 K rise, 1 oz external


def aux24_trunk(board):
    """Daisy pass-through J301 pins 1/2 <-> J302 pins 1/2 on B.Cu, below the lower header pin row."""
    a = {
        r: {p.GetNumber(): p.GetPosition() for p in board.FindFootprintByReference(r).Pads()} for r in ("J301", "J302")
    }

    def mm(v):
        return pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)

    (x1, y1), (_, y2) = mm(a["J301"]["1"]), mm(a["J301"]["2"])
    (x3, _), _ = mm(a["J302"]["1"]), None
    yt = y2 + 2.25
    track(board, "AUX24", [(x1, y1), (x1, y2), (x1, yt), (x3, yt), (x3, y2), (x3, y1)], AUX24_TRUNK_W, pcbnew.B_Cu)


def fill(board):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def main():
    board = pcbnew.LoadBoard(str(OUT / "lc200.kicad_pcb"))
    netclasses(board)
    barrier(board)
    pours(board)
    kelvin_stubs(board)
    aux24_trunk(board)
    keepouts(board)
    (OUT / "lc200.kicad_dru").write_text(DRU)
    nf, missing = fanout(board)
    print(f"fanout: {nf} vias; no room: {missing}")
    n = stitching(board)
    thermal_reservation(board)
    fill(board)
    board.Save(str(OUT / "lc200.kicad_pcb"))
    print(f"copper: {len(board.Zones())} zones, {n} stitching vias")


if __name__ == "__main__":
    main()
