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
HEIGHT = {  # mm, bottom to top; (value, tag)
    "pair_profile": (15.0, "MEASURED"),  # PR #2 addendum (mech_rev_a.PROFILE)
    "gap_under_power_board": (12.3, "PROPOSED"),  # bracket_rc2 v5: platform top at 27.3 mm = profile 15 + 12.3
    "power_pcb": (1.6, "REQ"),
    "board_gap": (20.0, "REQ"),  # standard 20 mm M6 standoff = power tower (Vincent 14-12, HW-013); was 21
    "controller_pcb": (1.6, "REQ"),
    "system_connector_and_plug": (10.0, "ASSUME"),  # SATA power, right-angle, with plug (HW-010 §2a): VERIFY
}


def stack_height() -> tuple[float, float]:
    """(stack height, margin to the housing lid) in mm."""
    h = sum(v for v, _ in HEIGHT.values())
    return h, HOUSING_INNER - h


def free_above_fets(fet_height: float = 2.3) -> float:
    """Room above Q101/Q102 with the controller off the FETs (HW-009 §9). TOLL body 2.3 mm (ASSUME)."""
    under = sum(HEIGHT[k][0] for k in ("pair_profile", "gap_under_power_board", "power_pcb"))
    return HOUSING_INNER - under - fet_height


# Board-to-board option (HW-012, Vincent 14-12): long male pins from the power board up through the controller into a
# bottom-entry pass-through socket on the controller top. Values from the Samtec prints (VERIFY on the ordered part).
TSW_BODY = 2.54  # VERIFY Samtec TSW print: plastic body .100"
TSW_POST = {"-19": 20.83, "-20": 25.91, "-21": 30.99}  # VERIFY TSW print table 1, "C" post length (straight)
TSW_SWAY_DEG = 2.0  # VERIFY TSW print: "2 max sway (either direction)"
BCS_BODY = 7.37  # VERIFY Samtec BCS print: body height -PE/-TE/-DE


def b2b_engagement(post: float, gap: float | None = None) -> float:
    """Length of the male post inside the socket body above the controller (negative: does not reach)."""
    gap = HEIGHT["board_gap"][0] if gap is None else gap
    return TSW_BODY + post - gap - HEIGHT["controller_pcb"][0]


def b2b_tip_offset(post: float = TSW_POST["-20"]) -> float:
    """Worst-case lateral offset of the post tip from the print's sway tolerance, in mm."""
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


if __name__ == "__main__":
    main()
