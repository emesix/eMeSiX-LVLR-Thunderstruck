#!/usr/bin/env python3
"""Ten LC200 RC2 modules on the GoodWe heatsink: 3 / 2x2 / 3 arrangement (HW-002 §1, bracket_rc2.heatsink_fit).

Heatsink coordinates: X along the 300 mm side, Y along the 170 mm side, origin at a corner, Z up from the flat face.
Every module is the 50 x 82.5 board envelope; terminals A/B/L come from config_modes.TERMINALS (board coordinates).
Orientation (PROPOSED): the B end (tower L, wire pads) faces outward everywhere, so the L sockets sit at the
heatsink edges and the middle 2x2 block meets with its A ends, where no tower is near the board end.
"""

import math

import bracket_rc2 as BR
import config_modes as CM

HS_L = 300.0  # VERIFY heatsink length (HW-001 §2 estimate; to be replaced by the scan)
HS_W = 170.0  # VERIFY heatsink width
L, W = BR.BOARD_L, BR.BOARD_W


def layout(hs_l: float = HS_L, hs_w: float = HS_W) -> list[dict]:
    """Ten modules: name, transform board (bx, by) -> heatsink (X, Y), and the board footprint rectangle."""
    gx = (hs_l - 2 * L - 2 * W) / 5  # edge, outer|middle, middle|middle, middle|outer, edge
    gy_out = (hs_w - 3 * W) / 4
    gy_mid = (hs_w - 2 * L) / 3
    mods = []
    x_left, x_m1, x_m2, x_right = gx, 2 * gx + L, 3 * gx + L + W, 4 * gx + L + 2 * W
    for i in range(3):  # outer columns: length along X, B end outward
        y0 = gy_out + i * (W + gy_out)
        mods.append({"name": f"L{i + 1}", "f": lambda bx, by, y0=y0: (x_left + L - by, y0 + bx)})
        mods.append({"name": f"R{i + 1}", "f": lambda bx, by, y0=y0: (x_right + by, y0 + W - bx)})
    for j, xm in enumerate((x_m1, x_m2)):  # middle 2x2: length along Y, A ends meet in the middle
        mods.append({"name": f"M{j + 1}a", "f": lambda bx, by, xm=xm: (xm + bx, gy_mid + L - by)})
        mods.append({"name": f"M{j + 1}b", "f": lambda bx, by, xm=xm: (xm + W - bx, 2 * gy_mid + L + by)})
    for m in mods:
        corners = [m["f"](bx, by) for bx in (0, W) for by in (0, L)]
        m["rect"] = (min(c[0] for c in corners), min(c[1] for c in corners),
                     max(c[0] for c in corners), max(c[1] for c in corners))  # fmt: skip
        m["terminals"] = {t: m["f"](*xy) for t, xy in CM.TERMINALS.items()}
    return mods


def gaps(mods: list[dict]) -> dict:
    """Smallest board-to-board gap along X and along Y between neighbouring modules, and to the heatsink edge."""
    gx, gy = math.inf, math.inf
    for i, a in enumerate(mods):
        for b in mods[i + 1 :]:
            ax0, ay0, ax1, ay1 = a["rect"]
            bx0, by0, bx1, by1 = b["rect"]
            if ay0 < by1 and by0 < ay1:
                gx = min(gx, max(bx0 - ax1, ax0 - bx1))
            if ax0 < bx1 and bx0 < ax1:
                gy = min(gy, max(by0 - ay1, ay0 - by1))
    return {"x": gx, "y": gy}


def cross_module_pairs(mods: list[dict], tol: float = CM.PITCH_TOL) -> list[tuple]:
    """Terminal pairs of DIFFERENT modules that a bridge could short (distance = bridge pitch +- tol)."""
    out = []
    for i, a in enumerate(mods):
        for b in mods[i + 1 :]:
            for ta, pa in a["terminals"].items():
                for tb, pb in b["terminals"].items():
                    if abs(math.dist(pa, pb) - CM.BRIDGE_PITCH) <= tol:
                        out.append((a["name"], ta, b["name"], tb, round(math.dist(pa, pb), 2)))
    return out


def min_terminal_distance(mods: list[dict]) -> float:
    """Closest centre distance between terminals of different modules (different cells)."""
    return min(
        math.dist(pa, pb) for i, a in enumerate(mods) for b in mods[i + 1 :]
        for pa in a["terminals"].values() for pb in b["terminals"].values()
    )  # fmt: skip
