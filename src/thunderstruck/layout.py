"""First-pass nesting of the power resistors on the heatsink face (HW-05/06). Rectangle counting, not a CAD layout.

Envelope per resistor: total length (lugs included) x body width. Mounting flanges, screw access, edge zones and
wiring volume enter only through the margin and gap parameters. paired=True counts LC200 cartridges instead:
two resistors side by side with the PCB above them (ADR-0007 §1), envelope (2 x width + gap) x total length.
"""

from .params import Heatsink, ResistorOutline

_EPS = 1e-9


def fit(span: float, size: float, gap: float) -> int:
    """Items of `size` with `gap` between them along `span`."""
    return max(0, int((span + gap + _EPS) // (size + gap)))


def orthogonal(
    hs: Heatsink = Heatsink(),
    res: ResistorOutline = ResistorOutline(),
    gap_side: float = 3.0,
    gap_end: float = 3.0,
    margin: float = 0.0,
    paired: bool = False,
) -> dict:
    """Plain grids: resistor length along the heatsink length, or rotated across it."""
    ul, uw = hs.length - 2 * margin, hs.width - 2 * margin
    w = _width(res, gap_side, paired)
    return {
        "along": fit(ul, res.total_l, gap_end) * fit(uw, w, gap_side),
        "across": fit(uw, res.total_l, gap_end) * fit(ul, w, gap_side),
    }


def _width(res: ResistorOutline, gap_side: float, paired: bool) -> float:
    return 2 * res.body_w + gap_side if paired else res.body_w


def mixed(
    hs: Heatsink = Heatsink(),
    res: ResistorOutline = ResistorOutline(),
    gap_side: float = 3.0,
    gap_end: float = 3.0,
    margin: float = 0.0,
    paired: bool = False,
) -> int:
    """Grid along the length, the leftover strip at the end filled with rotated items."""
    ul, uw = hs.length - 2 * margin, hs.width - 2 * margin
    w = _width(res, gap_side, paired)
    cols = fit(ul, res.total_l, gap_end)
    main = cols * fit(uw, w, gap_side)
    strip = ul - cols * res.total_l - cols * gap_end  # includes the gap to the main grid
    return main + fit(strip, w, gap_side) * fit(uw, res.total_l, gap_end)


def body_area_fraction(n: int, hs: Heatsink = Heatsink(), res: ResistorOutline = ResistorOutline()) -> float:
    return n * res.body_l * res.body_w / (hs.length * hs.width)


def interleaved_across(
    hs: Heatsink = Heatsink(),
    res: ResistorOutline = ResistorOutline(),
    gap_side: float = 3.0,
    margin: float = 0.0,
) -> dict:
    """Two rows across the width, offset by half a pitch so the lugs of both rows alternate in one shared band.

    Assumes a lug is narrower than half the pitch and centred on the body (VERIFY on the delivered parts).
    Width needed: 2 bodies + 3 lug lengths instead of 2 total lengths + gap.
    """
    ul, uw = hs.length - 2 * margin, hs.width - 2 * margin
    lug = (res.total_l - res.body_l) / 2
    if 2 * res.body_l + 3 * lug > uw + _EPS:
        return {"resistors": 0, "modules": 0}
    pitch = res.body_w + gap_side
    n_row = fit(ul - pitch / 2, res.body_w, gap_side)
    return {"resistors": 2 * n_row, "modules": 2 * (n_row // 2)}
