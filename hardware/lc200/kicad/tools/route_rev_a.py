#!/usr/bin/env python3
"""Route the LC200 rev. A board: Specctra DSN -> freerouting -> SES, refill zones (system python, needs pcbnew).

Full rebuild of the layout:
    python3 hardware/lc200/kicad/tools/layout_rev_a.py
    python3 hardware/lc200/kicad/tools/copper_rev_a.py
    python3 hardware/lc200/kicad/tools/route_rev_a.py
Freerouting is not bit-reproducible: the routed lc200.kicad_pcb is the committed artifact, checked by DRC with
schematic parity (tools/check_all.sh), not by regeneration.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

OUT = Path(__file__).resolve().parents[1]
PCB = OUT / "lc200.kicad_pcb"


def remove_dangling_vias(board):
    """Drop router vias that connect at most one layer of a net without a zone (DRC via_dangling)."""
    zone_nets = {z.GetNetname() for z in board.Zones() if not z.GetIsRuleArea()}
    ends = {}
    for t in board.GetTracks():
        if t.GetClass() == "PCB_TRACK":
            for e in (t.GetStart(), t.GetEnd()):
                ends.setdefault((t.GetNetname(), e.x, e.y), set()).add(t.GetLayer())
    gone = []
    for v in board.GetTracks():
        if v.GetClass() != "PCB_VIA" or v.GetIsFree() or v.IsLocked() or v.GetNetname() in zone_nets:
            continue
        p = v.GetPosition()
        layers = ends.get((v.GetNetname(), p.x, p.y), set())
        if len(layers) <= 1:
            gone.append(v)
    for v in gone:
        board.Remove(v)
    return len(gone)


def main(passes: int = 60):
    board = pcbnew.LoadBoard(str(PCB))
    with tempfile.TemporaryDirectory() as tmp:
        dsn, ses = Path(tmp) / "lc200.dsn", Path(tmp) / "lc200.ses"
        if not pcbnew.ExportSpecctraDSN(board, str(dsn)):
            raise SystemExit("DSN export failed")
        log = subprocess.run(
            ["freerouting", "-de", str(dsn), "-do", str(ses), "-mp", str(passes), "-mt", "8", "--gui.enabled=false"],
            capture_output=True,
            text=True,
            timeout=1800,
        )
        tail = [ln for ln in log.stdout.splitlines() + log.stderr.splitlines() if "unrouted" in ln or "Net '" in ln]
        print("\n".join(tail[-6:]))
        if not ses.exists():
            raise SystemExit("freerouting produced no session file")
        if not pcbnew.ImportSpecctraSES(board, str(ses)):
            raise SystemExit("SES import failed")
    sys.path.insert(0, str(Path(__file__).parent))
    import copper_rev_a

    copper_rev_a.late_pours(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    removed = remove_dangling_vias(board)
    print(f"removed {removed} dangling vias")
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    print(f"routed: {len(board.GetTracks())} track/via items")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
