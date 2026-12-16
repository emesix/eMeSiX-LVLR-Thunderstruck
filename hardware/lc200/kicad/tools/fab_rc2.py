#!/usr/bin/env python3
"""JLCPCB package for LC200 RC2 (power + controller): Gerbers, drill, BOM, CPL, assembly PDFs. Needs kicad-cli.

    python3 hardware/lc200/kicad/tools/fab_rc2.py [out-dir]

Default out-dir hardware/lc200/kicad-rc2/fab/<board>. PRELIMINARY (release candidate for the final design review):
writes files only, orders nothing.
"""

import csv
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import fab_rev_a as F  # noqa: E402

RC2 = Path(__file__).resolve().parents[2] / "kicad-rc2"
BOARDS = {"power": "lc200_power", "controller": "lc200_ctrl"}
# REQ copper per layer in mm (HW-015 §3, A-3: 28 A needs 2 oz outer / 1 oz inner on the power board; HW-016 §2).
# The boards carry no KiCad stackup, so kicad-cli writes 0.035 on every layer into the job file: fixed here.
COPPER = {
    "power": {"F.Cu": 0.070, "In1.Cu": 0.035, "In2.Cu": 0.035, "B.Cu": 0.070},
    "controller": {"F.Cu": 0.035, "B.Cu": 0.035},
}
REVISION = "RC2"


def fix_job_file(zip_path: Path, copper: dict[str, float]) -> None:
    """Rewrite the .gbrjob in the Gerber zip: copper thickness per layer and the revision."""
    with zipfile.ZipFile(zip_path) as z:
        files = {i.filename: z.read(i.filename) for i in z.infolist()}
    job = next(n for n in files if n.endswith(".gbrjob"))
    j = json.loads(files[job])
    j["GeneralSpecs"]["ProjectId"]["Revision"] = REVISION
    for m in j.get("MaterialStackup", []):
        if m.get("Type") == "Copper":
            m["Thickness"] = copper[m["Name"]]
    files[job] = (json.dumps(j, indent=2) + "\n").encode()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            z.writestr(name, data)


def job_copper(zip_path: Path) -> dict[str, float]:
    with zipfile.ZipFile(zip_path) as z:
        j = json.loads(z.read(next(n for n in z.namelist() if n.endswith(".gbrjob"))))
    return {m["Name"]: m["Thickness"] for m in j["MaterialStackup"] if m.get("Type") == "Copper"}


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
        fix_job_file(out / f"lc200-rc2-{board}_gerber.zip", COPPER[board])
        print(f"{board}: {out} ({n} machine-placed parts, BOM = CPL; hand: {len(hand)})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else RC2 / "fab")
