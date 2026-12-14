#!/usr/bin/env python3
"""LC200 LOAD/BYPASS by a 4 mm banana bridge (HW-013). Three power terminals per module, chosen with the power off.

A = J101 (PWR_A), B = J102 (PWR_B), L = J107 (RES_LO). Elements: R (pair, 0.6 Ohm) between A and L, SW (back-to-back
FETs + shunt) between L and B. A dual banana bridge shorts two terminals that sit exactly one bridge pitch apart.
"""

import math

BRIDGE_PITCH = 19.05  # VERIFY: measure the bridge in hand (common 4 mm dual-plug spacing is 0.75")
PITCH_TOL = 0.5  # a pair is bridgeable only within this tolerance (PROPOSED)
TERMINALS = {  # board coordinates, PROPOSED for the re-placement: A where J101 is now, B on the line to J102
    "A": (32.5, 24.5),
    "B": (32.5 + 4.5 / math.hypot(4.5, 15.5) * BRIDGE_PITCH, 24.5 + 15.5 / math.hypot(4.5, 15.5) * BRIDGE_PITCH),
    "L": (25.0, 79.0),  # on the RES_LO strip between J104 and J106 (B end)
}
ELEMENTS = {"R": ("A", "L"), "SW": ("L", "B")}


def bridgeable() -> set:
    names = sorted(TERMINALS)
    return {
        frozenset((a, b))
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if abs(math.dist(TERMINALS[a], TERMINALS[b]) - BRIDGE_PITCH) <= PITCH_TOL
    }


def topology(bridge, t_in, t_out):
    """What sits between t_in and t_out: 'series', 'parallel', a single element name, 'open' or 'short'."""
    node = {t: t for t in TERMINALS}
    if bridge:
        a, b = sorted(bridge)
        node[b] = node[a]
    n_in, n_out = node[t_in], node[t_out]
    if n_in == n_out:
        return "short"
    live = {e: (node[x], node[y]) for e, (x, y) in ELEMENTS.items() if node[x] != node[y]}  # shorted ones drop out
    direct = [e for e, ends in live.items() if set(ends) == {n_in, n_out}]
    if len(direct) == 2:
        return "parallel"
    if len(direct) == 1:
        return direct[0]
    mids = {m for e, ends in live.items() for m in ends if m not in (n_in, n_out)}
    for m in mids:
        if all(any(set(ends) == {end, m} for ends in live.values()) for end in (n_in, n_out)):
            return "series"
    return "open"
