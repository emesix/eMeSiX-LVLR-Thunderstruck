"""LC200 rev. A board geometry (mm, KiCad coordinates: origin top-left, y down). No pcbnew dependency.

Tags as in params.py: MEASURED (Vincent 13-12-2026), DERIVED (from measured), PROPOSED (layout choice, open for review).
"""

# ---------------------------------------------------------------- board frame (PROPOSED, mm)
W = 50.0  # PROPOSED board width: pair 42 mm (MEASURED 41.99) + 4 mm each side
EDGE = 0.8  # PROPOSED component keep-in margin
BARRIER_Y = 27.0  # PROPOSED centre line of the SYS <-> cell barrier
BARRIER_GAP = 4.0  # REQ copper-free band = isolator creepage/clearance (CA-IS374x datasheet v1.05: SOIC16-NB 4 mm)
PAIR_X0 = (W - 42.0) / 2  # PROPOSED: pair centred under the board
PAIR_Y_BODY_TOP = 22.0  # board y of the RES_HI end of the 60 mm resistor body (PROPOSED)
L = 107.0  # PROPOSED board length (follows from the placement)
YQ = L - 15.0  # PROPOSED FET row
XS = 21.0  # shunt / power stage centre
ISLAND = (EDGE, BARRIER_Y + BARRIER_GAP / 2 + 0.3, 27.0, 45.2)  # PWR_A pour, all copper layers
PS401_X = 29.6  # PROPOSED; pins 2/3 straddle the barrier (module pin pitch 2.54 rules there)
HOLES = (
    (2.6, BARRIER_Y),
    (W - 2.6, BARRIER_Y),
    (2.6, 84.5),
    (W - 2.6, 84.5),
)  # PROPOSED M3 holes to the clamp housing (Vincent: separate PCB mounting holes)
POWER_RECTS = {  # copper pours of the power stage on all four layers (outline; fill keeps clearance)
    "RES_LO": (EDGE, YQ - 2.0, 20.6, L - 0.5),
    "PWR_B": (21.4, YQ - 2.0, W - 0.5, L - 0.5),
    "ISO_GND": (10.2, YQ - 15.0, 18.35, YQ - 3.0),
    "SRC_B": (22.2, YQ - 15.0, 30.55, YQ - 3.0),
}

# resistor pair, measured 13-12-2026 (Vincent): body 60 mm, total incl. wires 85 mm, pair width 42 mm,
# profile 15 x 15 mm, lip 6 mm, holes D3.5 at (3.15, 7.9) (3.15, 52.1) (38.85, 7.9) (38.85, 52.1) from the
# lower-left corner of the pair (derived). Here the pair's Y axis points down the board (RES_HI end on top).
RES_CENTRES_X = (PAIR_X0 + 6.0 + 7.5, PAIR_X0 + 21.0 + 7.5)  # profile centres (derived)
NTC_Y = PAIR_Y_BODY_TOP + 30.0  # ASSUME middle of the body is the representative hot spot
