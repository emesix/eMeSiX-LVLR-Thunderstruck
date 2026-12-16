#!/usr/bin/env python3
"""Where can the board-to-board pin column go (HW-012)? Keep-outs that stay fixed on the 50 x 82.5 boards.

Board coordinates (KiCad, y down). The column is a TSW pin header on the power board top whose posts go up through
the controller into a bottom-entry socket. It must sit in the controller's cell half and clear the R1 rings, the wire
pads, the power pockets, the M6 pads and the controller parts that are fixed at the barrier (PS401, U301).
"""

W, L = 50.0, 82.5
EDGE = 1.0
RING = 4.0  # RA-001 R1
HOLES = ((8, 10.25), (42, 10.25), (8, 72.25), (42, 72.25))  # standoffs (layout_rc2_ctrl.HOLES)
ACCESS = ((7.15, 19.15), (42.85, 19.15), (7.15, 63.35), (42.85, 63.35))  # over the lip screws
BARRIER, HALF, MARGIN = 37.0, 2.0, 1.0  # controller barrier y, half gap, extra margin
KEEPOUT = {  # x0, y0, x1, y1 (PROPOSED power layout at 82.5 mm, layout_rc2_power.POWER; controller courtyards)
    "J103/J105 pads": ((14.5, 1, 20.5, 7), (29.5, 1, 35.5, 7)),
    "J104/J106 pads": ((14.5, 75.5, 20.5, 81.5), (29.5, 75.5, 35.5, 81.5)),
    "RES_LO pocket": ((12.6, 61.1, 24.0, 82.1),),
    "RES_LO strip": ((0.4, 74.6, 49.6, 82.1),),
    "PWR_B pocket": ((26.0, 61.1, 38.0, 73.8),),
    "ISO_GND": ((13.6, 54.5, 24.6, 60.1), (19.8, 46.9, 24.6, 54.5)),
    "SRC_B / RS101": ((26.4, 46.1, 37.4, 60.1),),
    "J101 M6": ((26.1, 18.1, 38.9, 30.9),),
    "J102 M6": ((30.6, 33.6, 43.4, 46.4),),
    "PS401 (controller)": ((9.65, 30.95, 16.34, 43.03),),
    "U301 (controller)": ((31.75, 33.26, 42.24, 40.74),),
}
PITCH, BODY_PAD = 2.54, 1.27


def _hit(r, b):
    return not (b[2] <= r[0] or b[0] >= r[2] or b[3] <= r[1] or b[1] >= r[3])


def _ring(c, b):
    x, y = min(max(c[0], b[0]), b[2]), min(max(c[1], b[1]), b[3])
    return (x - c[0]) ** 2 + (y - c[1]) ** 2 < RING**2


def body(rows, n, x, y, along_y):
    """Plastic outline of a rows x n header with pin 1 at (x, y)."""
    dx, dy = ((rows - 1) * PITCH, (n - 1) * PITCH) if along_y else ((n - 1) * PITCH, (rows - 1) * PITCH)
    return (x - BODY_PAD, y - BODY_PAD, x + dx + BODY_PAD, y + dy + BODY_PAD)


def fits(b, keepout=KEEPOUT):
    if b[0] < EDGE or b[1] < EDGE or b[2] > W - EDGE or b[3] > L - EDGE or b[1] < BARRIER + HALF + MARGIN:
        return False
    if any(_ring(c, b) for c in HOLES + ACCESS):
        return False
    return not any(_hit(r, b) for rs in keepout.values() for r in rs)


def positions(rows, n, keepout=KEEPOUT, step=0.25):
    return [
        (along_y, i * step, j * step)
        for along_y in (True, False)
        for i in range(int(W / step))
        for j in range(int(L / step))
        if fits(body(rows, n, i * step, j * step, along_y), keepout)
    ]


def split_pair(keepout=KEEPOUT, gap=1.5, step=0.25):
    """Most compact 2x7 + 2x6 pair that fits next to each other (None if there is none)."""
    best = None
    for a in positions(2, 7, keepout, step):
        ba = body(2, 7, a[1], a[2], a[0])
        grown = (ba[0] - gap, ba[1] - gap, ba[2] + gap, ba[3] + gap)
        for b in positions(2, 6, keepout, step):
            bb = body(2, 6, b[1], b[2], b[0])
            if _hit(grown, bb):
                continue
            span = max(ba[2], bb[2]) - min(ba[0], bb[0]) + max(ba[3], bb[3]) - min(ba[1], bb[1])
            if best is None or span < best[0]:
                best = (span, a, b)
    return best


if __name__ == "__main__":
    print("2x13:", len(positions(2, 13)), "positions")
    print("2x13 without J102:", len(positions(2, 13, {k: v for k, v in KEEPOUT.items() if k != "J102 M6"})))
    print("2x7 + 2x6:", split_pair())
