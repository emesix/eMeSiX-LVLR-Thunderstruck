"""HW-011 §4: every row of the compliance matrix points at parts, test pads and nets that exist in the RC2 netlists."""

import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware" / "lc200" / "kicad" / "tools"))
R = importlib.import_module("lc200_rc2")
POWER, CTRL = R.boards()
DOC = ROOT / "docs" / "hardware" / "HW-011-lc200-rc2-dfr-compliance.md"
BOARDS = {"power": [POWER], "ctrl": [CTRL], "beide": [POWER, CTRL]}


def _rows():
    rows = []
    for line in DOC.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 7 and re.fullmatch(r"D\d+", cells[0]):
            rows.append(cells)
    return rows


ROWS = _rows()


def test_matrix_covers_every_hw008_block():
    assert len(ROWS) == 23
    assert [r[0] for r in ROWS] == [f"D{i}" for i in range(1, 24)]


@pytest.mark.parametrize("row", ROWS, ids=[r[0] for r in ROWS])
def test_matrix_row_matches_the_netlist(row):
    rid, _, board, parts, tps, nets, _ = row
    boards = BOARDS[board]
    refs = {p.ref: p for b in boards for p in b.PARTS}
    allnets = {n for b in boards for n in b.nets()}
    for ref in re.findall(r"\b[A-Z]{1,3}\d{3}\b", parts + " " + tps):
        assert ref in refs, f"{rid}: {ref} not on {board}"
    names = re.findall(r"`([^`]+)`", nets)
    assert names, rid
    for n in names:
        assert n in allnets, f"{rid}: net {n} not on {board}"
    for tp in re.findall(r"\bTP\d{3}\b", tps):
        assert refs[tp].pins["1"] in allnets


def test_dnp_rows_are_dnp():
    by = {p.ref: p for b in (POWER, CTRL) for p in b.PARTS}
    for ref in ("R104", "C103", "C527", "D502", "R529", "C509", "J603", "TH601", "R603", "C604", "U403"):
        assert by[ref].dnp, ref
