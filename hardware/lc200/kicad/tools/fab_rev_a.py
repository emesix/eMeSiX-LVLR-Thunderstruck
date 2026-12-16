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


def package(
    pcb: Path, bom_dir: Path, project: str, out: Path, name: str, hand: set[str] = frozenset(), layers: str = LAYERS
) -> int:
    """Gerbers + drill (zip), JLCPCB BOM + CPL, assembly PDFs for one board; BOM refs must equal CPL refs minus
    the hand-soldered parts in `hand` (not in the JLCPCB BOM). Returns the number of machine-placed parts."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        g = t / "gerber"
        g.mkdir()
        run("pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask", "--use-drill-file-origin",
            "-o", str(g), str(pcb))  # fmt: skip
        run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--excellon-separate-th",
            "--generate-map", "--map-format", "pdf", "--drill-origin", "plot",
            "-o", str(g) + "/", str(pcb))  # fmt: skip
        with zipfile.ZipFile(out / f"{name}_gerber.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(g.iterdir()):
                z.write(f, f.name)
        pos = t / "pos.csv"
        run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp",
            "--use-drill-file-origin", "-o", str(pos), str(pcb))  # fmt: skip
        refs = cpl(pos, out / f"{name}_cpl_jlcpcb.csv")
    shutil.copy(bom_dir / f"{project}_bom_jlcpcb.csv", out / f"{name}_bom_jlcpcb.csv")
    shutil.copy(bom_dir / f"{project}_bom_full.csv", out / f"{name}_bom_full.csv")
    run("pcb", "export", "pdf", "--layers", "F.Fab,Edge.Cuts", "--mode-single", "--include-border-title",
        "-o", str(out / f"{name}_assembly_top.pdf"), str(pcb))  # fmt: skip
    run("pcb", "export", "pdf", "--layers", "B.Fab,B.Silkscreen,Edge.Cuts", "--mode-single", "--mirror",
        "-o", str(out / f"{name}_assembly_bottom.pdf"), str(pcb))  # fmt: skip
    b = set(bom_refs(out / f"{name}_bom_jlcpcb.csv"))
    c = set(refs) - set(hand)
    if b != c:
        raise SystemExit(f"{name}: BOM/CPL mismatch: only BOM {sorted(b - c)}, only CPL {sorted(c - b)}")
    return len(b)


def main(out: Path):
    n = package(PCB, KICAD / "bom", "lc200", out, "lc200-rev-a-rc1")
    print(f"fab package: {out} ({n} placed parts, BOM = CPL)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else KICAD / "fab" / "lc200-rev-a-rc1")
