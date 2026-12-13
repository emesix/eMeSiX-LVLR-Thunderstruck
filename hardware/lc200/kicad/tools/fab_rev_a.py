#!/usr/bin/env python3
"""JLCPCB order package for LC200 rev. A (release candidate): Gerbers, drill, BOM, CPL. Needs kicad-cli.

    python3 hardware/lc200/kicad/tools/fab_rev_a.py [out-dir]

Writes nothing outside out-dir (default hardware/lc200/kicad/fab/lc200-rev-a-rc1). Does NOT order anything.
"""

import csv
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
PCB = KICAD / "lc200.kicad_pcb"
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"


def run(*args):
    subprocess.run(["kicad-cli", *args], check=True, capture_output=True, text=True)


def cpl(pos_csv: Path, out: Path) -> list[str]:
    """KiCad position CSV -> JLCPCB CPL (Designator, Mid X, Mid Y, Layer, Rotation). Rotations are KiCad's."""
    refs = []
    with open(pos_csv) as f, open(out, "w", newline="") as g:
        w = csv.writer(g)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for row in csv.DictReader(f):
            side = "Top" if row["Side"].lower() == "top" else "Bottom"
            w.writerow(
                [
                    row["Ref"],
                    f"{float(row['PosX']):.3f}mm",
                    f"{float(row['PosY']):.3f}mm",
                    side,
                    f"{float(row['Rot']):.1f}",
                ]
            )
            refs.append(row["Ref"])
    return refs


def bom_refs(bom: Path) -> list[str]:
    with open(bom) as f:
        return [r for row in csv.DictReader(f) for r in row["Designator"].split(",")]


def main(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        g = t / "gerber"
        g.mkdir()
        run(
            "pcb",
            "export",
            "gerbers",
            "--layers",
            LAYERS,
            "--subtract-soldermask",
            "--use-drill-file-origin",
            "-o",
            str(g),
            str(PCB),
        )
        run(
            "pcb",
            "export",
            "drill",
            "--format",
            "excellon",
            "--excellon-units",
            "mm",
            "--excellon-separate-th",
            "--generate-map",
            "--map-format",
            "pdf",
            "--drill-origin",
            "plot",
            "-o",
            str(g) + "/",
            str(PCB),
        )
        with zipfile.ZipFile(out / "lc200-rev-a-rc1_gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(g.iterdir()):
                z.write(f, f.name)
        pos = t / "pos.csv"
        run(
            "pcb",
            "export",
            "pos",
            "--format",
            "csv",
            "--units",
            "mm",
            "--side",
            "both",
            "--exclude-dnp",
            "--use-drill-file-origin",
            "-o",
            str(pos),
            str(PCB),
        )
        refs = cpl(pos, out / "lc200-rev-a-rc1_cpl_jlcpcb.csv")
    shutil.copy(KICAD / "bom" / "lc200_bom_jlcpcb.csv", out / "lc200-rev-a-rc1_bom_jlcpcb.csv")
    shutil.copy(KICAD / "bom" / "lc200_bom_full.csv", out / "lc200-rev-a-rc1_bom_full.csv")
    run(
        "pcb",
        "export",
        "pdf",
        "--layers",
        "F.Fab,Edge.Cuts",
        "--mode-single",
        "--include-border-title",
        "-o",
        str(out / "lc200-rev-a-rc1_assembly_top.pdf"),
        str(PCB),
    )
    run(
        "pcb",
        "export",
        "pdf",
        "--layers",
        "B.Fab,B.Silkscreen,Edge.Cuts",
        "--mode-single",
        "--mirror",
        "-o",
        str(out / "lc200-rev-a-rc1_assembly_bottom.pdf"),
        str(PCB),
    )
    b = set(bom_refs(out / "lc200-rev-a-rc1_bom_jlcpcb.csv"))
    c = set(refs)
    if b != c:
        raise SystemExit(f"BOM/CPL mismatch: only BOM {sorted(b - c)}, only CPL {sorted(c - b)}")
    print(f"fab package: {out} ({len(b)} placed parts, BOM = CPL)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else KICAD / "fab" / "lc200-rev-a-rc1")
