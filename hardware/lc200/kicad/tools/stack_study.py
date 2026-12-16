#!/usr/bin/env python3
"""LC200 architecture study A/B/C (HW-009, ADR-0015 proposal): board partition, board-to-board interface, cost.

    python3 hardware/lc200/kicad/tools/stack_study.py

The partition is applied to the real RC1 netlist (lc200_design.py); interface nets are the nets that span boards.
Part prices: JLCPCB snapshot (bom_cost.py). Fabrication/setup/connector/shipping figures are ESTIMATES.
"""

import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bom_cost  # noqa: E402
import lc200_design as D  # noqa: E402

POWER, CTRL, ANALOG, DIGITAL = "power", "controller", "analog", "digital"

# isolated_supply split: PS401 and the SYS-side primary supply go up; the cell-side 3V3 rails stay with the trip logic
SUPPLY_UP = {"F401", "C401", "PS401", "C402", "R401", "R402", "D401", "R403", "R404", "R405", "R406", "D402", "C407"}
SUPPLY_UP |= {"U402", "C408", "TP402"}
# measurement parts that must stay next to the shunt / feed the hardware trip (I_FAST, VREF): never over a header
ANALOG_FIXED = {"U201", "R201", "R202", "C201", "C202", "R203", "C203", "R204", "R205", "C204", "R206", "C205"}
ANALOG_FIXED |= {"U202", "C206", "NT201", "TP201", "TP202", "J201", "J202"}  # U202 ch.1 = VREF buffer; NTC pads


def board_of(part, variant: str) -> str:
    s, ref = part.sheet, part.ref
    if variant == "A":
        return POWER
    if s in ("power", "protection"):
        return POWER
    if s == "isolated_supply":
        return CTRL if ref in SUPPLY_UP else POWER
    if s == "measurement":
        if variant == "C" and ref not in ANALOG_FIXED:
            return ANALOG
        return POWER
    return CTRL if variant == "B" else DIGITAL  # communication, mcu


def partition(variant: str):
    boards = {p.ref: board_of(p, variant) for p in D.PARTS}
    for p in D.PARTS:  # C: the old "controller" side is the digital board
        if variant == "C" and boards[p.ref] == CTRL:
            boards[p.ref] = DIGITAL
    return boards


def interface(variant: str) -> dict[frozenset, set[str]]:
    """Nets spanning more than one board, grouped by the pair/set of boards they connect."""
    boards = partition(variant)
    where = defaultdict(set)
    for p in D.PARTS:
        for net in p.pins.values():
            if net:
                where[net].add(boards[p.ref])
    out = defaultdict(set)
    for net, bs in where.items():
        if len(bs) > 1:
            out[frozenset(bs)].add(net)
    return out


GROUND_PINS = 2  # extra ground pins per ground net crossing a connector (return path, ASSUME)
SPARE = 4  # spare pins per connector (ASSUME)


def pin_budget(nets: set[str]) -> int:
    grounds = {n for n in nets if n in D.GROUND_NETS}
    return len(nets) + GROUND_PINS * len(grounds) + SPARE


# ---------------------------------------------------------------- cost for 15 sets (USD)
SETS = 15
# ESTIMATE per board design and order (JLCPCB): setup + stencil, PCB for 15 pcs, shipping share
ASSEMBLY_FIXED = (10.0, 25.0)
PCB_15 = {("4L", "1oz"): (40.0, 70.0), ("4L", "2oz"): (60.0, 120.0), ("2L", "1oz"): (8.0, 20.0)}
CONNECTOR_PAIR = (0.5, 1.5)  # per set per board-to-board level: 2.54 mm shrouded header + socket (ESTIMATE)
SHIPPING = (30.0, 45.0)  # one shipment
EXTENDED_FEE = bom_cost.EXTENDED_FEE

STACKUP = {
    "A": {POWER: ("4L", "1oz")},
    "B": {POWER: ("4L", "1oz"), CTRL: ("2L", "1oz")},
    "C": {POWER: ("4L", "1oz"), ANALOG: ("2L", "1oz"), DIGITAL: ("2L", "1oz")},
}


def _prices():
    snap = {p["LCSC"]: p for p in bom_cost.load()}
    return snap


def board_parts_cost(variant: str) -> dict[str, tuple[float, int]]:
    """(parts USD per board, unique extended parts) per board; extended fee counted per board order."""
    snap, boards = _prices(), partition(variant)
    cost, ext = defaultdict(float), defaultdict(set)
    for p in D.PARTS:
        if p.dnp or not p.lcsc or p.lcsc not in snap or p.extra.get("assembly") == "hand":
            continue
        s = snap[p.lcsc]
        b = boards[p.ref]
        cost[b] += bom_cost.unit_price(s["PriceBreaks"], s["QtyPerBoard"] * SETS)
        if s["Library"] == "expand":
            ext[b].add(p.lcsc)
    return {b: (cost[b], len(ext[b])) for b in cost}


def variant_cost(variant: str) -> tuple[float, float]:
    """(low, high) USD for 15 complete sets."""
    parts = board_parts_cost(variant)
    levels = len(STACKUP[variant]) - 1
    lo = hi = 0.0
    for b, stack in STACKUP[variant].items():
        c, n_ext = parts.get(b, (0.0, 0))
        base = c * SETS + n_ext * EXTENDED_FEE
        lo += base + ASSEMBLY_FIXED[0] + PCB_15[stack][0]
        hi += base + ASSEMBLY_FIXED[1] + PCB_15[stack][1]
    lo += levels * CONNECTOR_PAIR[0] * SETS + SHIPPING[0]
    hi += levels * CONNECTOR_PAIR[1] * SETS + SHIPPING[1]
    return lo, hi


def respin_cost(variant: str, board: str) -> tuple[float, float]:
    """(low, high) USD to re-make one board type for 15 sets (parts, extended fees, setup, PCB, shipping)."""
    c, n_ext = board_parts_cost(variant)[board]
    stack = STACKUP[variant][board]
    base = c * SETS + n_ext * EXTENDED_FEE
    return (base + ASSEMBLY_FIXED[0] + PCB_15[stack][0] + SHIPPING[0] * 0.7,
            base + ASSEMBLY_FIXED[1] + PCB_15[stack][1] + SHIPPING[1] * 0.7)  # fmt: skip


# ---------------------------------------------------------------- RC2 (ADR-0015 accepted 13-12): height budget, cost
HOUSING_INNER = 70.0  # REQ Vincent 13-12: inner height of the housing
HEIGHT = {  # mm, bottom to top up to the controller top; (value, tag)
    "pair_profile": (15.0, "MEASURED"),  # PR #2 addendum (mech_rev_a.PROFILE)
    "gap_under_power_board": (12.3, "PROPOSED"),  # bracket_rc2 v5: platform top at 27.3 mm = profile 15 + 12.3
    "power_pcb": (1.6, "REQ"),
    # HW-014 (user 15-12, after the fit check): 10 mm, the smallest standard length that keeps 4 mm of M6 thread per
    # side in the tower (config_modes.tower_thread_per_side). Was 20.0 REQ (Vincent 14-12, HW-013 §4b).
    "board_gap": (10.0, "REQ"),  # Vincent 15-12: GO 10 mm (HW-014 §7)
    "controller_pcb": (1.6, "REQ"),
}
ABOVE_CONTROLLER = {  # tallest parts on the controller top; the stack ends at the highest one
    "PS401": (12.0, "ASSUME"),  # = mech_rev_a.NO_MODEL_BODY["PS401"], no KiCad model (test_stack_study)
    "system_connector_and_plug": (10.0, "ASSUME"),  # SATA power, right-angle, with plug (HW-010 §2a): VERIFY
}
TARGET_HEIGHT = 50.0  # REQ user 15-12: nominal module height ~50 mm, without optional extra cooling


def stack_height(gap: float | None = None) -> tuple[float, float]:
    """(stack height up to the tallest controller part, margin to the housing lid) in mm.

    Until 15-12 this summed the SATA plug (10 mm) as the top and missed PS401 (12 mm): 60.5 instead of 62.5 (HW-014)."""
    h = sum(v for k, (v, _) in HEIGHT.items() if k != "board_gap")
    h += HEIGHT["board_gap"][0] if gap is None else gap
    h += max(v for v, _ in ABOVE_CONTROLLER.values())
    return h, HOUSING_INNER - h


# --- fit check 15-12 (HW-014 §1): three mock-ups (20 mm gap) on the GoodWe heatsink
FIT_TOP_MEASURED = 62.93  # MEASURED user 15-12, caliper, heatsink face to the top of the PS401 block
FIT_GAP = 20.0  # gap of the printed mock-up (print_mockup-board-stack, 6c508e0)


def fit_explanation(ceiling_preload: float) -> dict:
    """Split the measured mock-up height: nominal model, ceiling preload not taken up, rest (print tolerance)."""
    nominal = stack_height(FIT_GAP)[0]
    return {
        "nominal": nominal,
        "budget_error": ABOVE_CONTROLLER["PS401"][0] - ABOVE_CONTROLLER["system_connector_and_plug"][0],
        "preload": ceiling_preload,  # loose mock-up: the flange screws do not press the ceiling 0.2 mm down
        "rest": FIT_TOP_MEASURED - nominal - ceiling_preload,
    }


# REQ (HW-014 §7, Vincent 15-12: keep): fin reservation under Q101/Q102 on the power board, board coordinates
# (x0, y0, x1, y1): the FET courtyards, cut back to 4.0 from the J102 pad (x 37.5)
FIN_ZONE = (13.1, 49.1, 33.5, 62.9)


def free_above_fets(fet_height: float = 2.3) -> float:
    """Room above Q101/Q102 up to the controller underside. TOLL body 2.3 mm (ASSUME).

    Since RC2 both boards are 50 x 82.5 mm, so the controller IS above the FETs (HW-014 §2; the old "38.8 mm with the
    controller off the FETs" from HW-009 §9 no longer applied)."""
    return HEIGHT["board_gap"][0] - fet_height


# --- vertical clearances in the gap (HW-014 §3)
POWER_TOP_MAX = 3.0  # ASSUME RS101 body (mech_rev_a.NO_MODEL_BODY), the tallest part on the power board top
CTRL_BOTTOM_MAX = 0.71  # from the KiCad models of the controller bottom side (test_stl_rc2 scans the STL)
POWER_TOP_UNDER_SYS = 1.75  # tallest power-board part (KiCad models) under the controller SYS side (test_stl_rc2)
MECH_MARGIN = 1.0  # ASSUME free air between the tallest parts, incl. board bow and stack tolerance
ISO_CLEARANCE = 4.0  # REQ = config_modes.BARRIER_GAP, applied through the air: cell parts <-> controller SYS side
STANDARD_LENGTHS = (8.0, 10.0, 12.0, 15.0, 20.0)  # ASSUME stock lengths of M3 and M6 hex standoffs (VERIFY supplier)


def gap_limits(thread_min: float, thread_stop: float, power_top_under_sys: float = POWER_TOP_UNDER_SYS) -> dict:
    """Lower limits for the board gap (mm) from parts, isolation and the M6 tower thread."""
    return {
        "parts": POWER_TOP_MAX + CTRL_BOTTOM_MAX + MECH_MARGIN,
        "isolation": power_top_under_sys + ISO_CLEARANCE,
        "tower_thread": 2 * thread_min + thread_stop,
    }


def smallest_standard_gap(limits: dict) -> float:
    need = max(limits.values())
    return min(x for x in STANDARD_LENGTHS if x >= need)


# Board-to-board option (HW-012, Vincent 14-12): long male pins from the power board up through the controller into a
# bottom-entry pass-through socket on the controller top. Values from the Samtec prints (VERIFY on the ordered part).
TSW_BODY = 2.54  # VERIFY Samtec TSW print: plastic body .100"
TSW_POST = {
    "-07": 5.84,
    "-17": 15.75,
    "-19": 20.83,
    "-20": 25.91,
    "-21": 30.99,
}  # VERIFY TSW print table 1 "C" (rev DN, HW-016)
TSW_SWAY_DEG = 2.0  # VERIFY TSW print: "2 max sway (either direction)"
BCS_BODY = 7.37  # VERIFY Samtec BCS print: body height -PE/-TE/-DE
B2B_ENGAGEMENT = 6.85  # PROPOSED nominal post length inside the socket (as accepted for the 20 mm gap, HW-012)
B2B_ENGAGEMENT_MIN = 4.0  # ASSUME minimum insertion in the BCS (VERIFY BCS print)
STACK_TOL = 0.5  # ASSUME +-mm on the board gap (tower length + seating)


# HW-016 F-1 (Vincent 16-12): the BCS bottom-entry socket does not fit the hole pattern (tails at 0.30"). Instead a
# low-profile female header on the controller UNDERSIDE (tails up through the same 1.0 holes, soldered on top) and short
# TSW posts on the power board. Samtec catalog F-226 (CES/SLW), read 16-12-2026.
CES_BODY = 5.08  # VERIFY Samtec CES-1xx-01-x-D body height
CES_INSERTION = (2.62, 4.06)  # VERIFY Samtec F-226: usable insertion depth of a .025" square post (min, max)
B2B_AIR_MIN = 1.0  # PROPOSED air between the socket face and the TSW body top


def ces_insertion(post: float | None = None, gap: float | None = None) -> float:
    """Post length inside the CES socket hanging under the controller (mm)."""
    post = TSW_POST["-07"] if post is None else post
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    return TSW_BODY + post - (gap - CES_BODY)


def ces_air(gap: float | None = None) -> float:
    """Air between the CES socket face and the TSW body on the power board (mm)."""
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    return gap - CES_BODY - TSW_BODY


def b2b_engagement(post: float, gap: float | None = None) -> float:
    """Length of the male post inside the socket body above the controller (negative: does not reach)."""
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    return TSW_BODY + post - gap - HEIGHT["controller_pcb"][0]


def tsw_post_target(gap: float | None = None) -> float:
    """C post length that gives the nominal engagement at this gap."""
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    return B2B_ENGAGEMENT + gap + HEIGHT["controller_pcb"][0] - TSW_BODY


def tsw_post_window(gap: float | None = None) -> tuple[float, float]:
    """(min, max) C post length: >= minimum insertion at gap + tol, tip not above the socket at gap - tol."""
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    lo = B2B_ENGAGEMENT_MIN + gap + STACK_TOL + HEIGHT["controller_pcb"][0] - TSW_BODY
    hi = BCS_BODY + gap - STACK_TOL + HEIGHT["controller_pcb"][0] - TSW_BODY
    return lo, hi


def b2b_tip_offset(post: float | None = None) -> float:
    """Worst-case lateral offset of the post tip from the print's sway tolerance, in mm."""
    post = tsw_post_target() if post is None else post
    return post * math.tan(math.radians(TSW_SWAY_DEG))


# DfR additions per board (HW-008 §4, basic parts) and THT hand-solder fee for the two box headers (ESTIMATE)
DFR_PER_SET = (0.09, 0.14)
THT_PER_SET = (0.5, 1.5)


def rc2_cost() -> tuple[float, float]:
    """(low, high) USD for 15 power boards + 15 controller boards incl. DfR and box headers."""
    lo, hi = variant_cost("B")
    return lo + (DFR_PER_SET[0] + THT_PER_SET[0]) * SETS, hi + (DFR_PER_SET[1] + THT_PER_SET[1]) * SETS


def main():
    for v in "ABC":
        print(f"== variant {v}")
        for bs, nets in sorted(interface(v).items(), key=lambda kv: sorted(kv[0])):
            print(f"  {' <-> '.join(sorted(bs))}: {len(nets)} nets, pin budget {pin_budget(nets)}")
            print("    " + ", ".join(sorted(nets)))
        for b, (c, n) in sorted(board_parts_cost(v).items()):
            r = respin_cost(v, b)
            print(f"  {b}: parts {c:.2f} USD/board, {n} extended; respin 15x {r[0]:.0f}-{r[1]:.0f} USD")
        lo, hi = variant_cost(v)
        print(f"  15 sets: {lo:.0f}-{hi:.0f} USD = {lo / SETS:.1f}-{hi / SETS:.1f} USD/set")
    h, m = stack_height()
    print(f"RC2 stack {h:.1f} mm, margin {m:.1f} mm; above FETs {free_above_fets():.1f} mm; cost {rc2_cost()}")
    gap = HEIGHT["board_gap"][0]
    print(f"TSW post for the {gap} mm gap: target {tsw_post_target():.2f}, window {tsw_post_window()}")


if __name__ == "__main__":
    main()
