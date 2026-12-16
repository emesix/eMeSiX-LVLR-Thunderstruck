#!/usr/bin/env python3
"""JLCPCB package for LC200 RC2 (power + controller): Gerbers, drill, BOM, CPL, assembly PDFs. Needs kicad-cli.

    python3 hardware/lc200/kicad/tools/fab_rc2.py [out-dir]

Default out-dir hardware/lc200/kicad-rc2/fab/<board>. PRELIMINARY (release candidate for the final design review):
writes files only, orders nothing.
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fab_rev_a as F  # noqa: E402

RC2 = Path(__file__).resolve().parents[2] / "kicad-rc2"
BOARDS = {"power": "lc200_power", "controller": "lc200_ctrl"}


def hand_soldered(full_bom: Path) -> set[str]:
    """Placed (non-DNP) parts that JLCPCB does not assemble (Assembly column of the full BOM): THT, test pads..."""
    out = set()
    with open(full_bom) as f:
        for row in csv.DictReader(f):
            if not row["DNP"].strip() and row["Assembly"].strip() != "JLCPCB":
                out.update(r.strip() for r in row["Designator"].split(","))
    return out


def main(out_root: Path):
    for board, project in BOARDS.items():
        d = RC2 / board
        out = out_root / board
        hand = hand_soldered(d / "bom" / f"{project}_bom_full.csv")
        layers = F.LAYERS if board == "power" else F.LAYERS.replace("In1.Cu,In2.Cu,", "")  # controller: 2 layers
        n = F.package(d / f"{project}.kicad_pcb", d / "bom", project, out, f"lc200-rc2-{board}", hand, layers)
        print(f"{board}: {out} ({n} machine-placed parts, BOM = CPL; hand: {len(hand)})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else RC2 / "fab")
