"""LC200 RC2: JLCPCB availability snapshot (HW-015 §5). Offline: reads the committed snapshot."""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
BR = importlib.import_module("bom_rc2")


def test_every_lcsc_line_is_in_the_snapshot_and_found():
    for board in BR.BOARDS:
        snap = {r["LCSC"] for r in BR.load(board) if r["Library"] != "NOT_FOUND"}
        need = {r["LCSC"].strip() for r in BR.bom(board) if r["LCSC"].strip() and not r["DNP"].strip()}
        assert need <= snap, (board, sorted(need - snap))


def test_stock_covers_15_sets_twice():
    for board in BR.BOARDS:
        assert not BR.shortfalls(board), board


def test_parts_without_lcsc_are_the_known_hand_parts():  # VERIFY list in HW-015 §5
    known = {"J101", "J102", "J103", "J104", "J105", "J106", "J107", "J201", "J202", "J701A", "J701B",
             "J702A", "J702B"}  # fmt: skip
    found = {d.strip() for b in BR.BOARDS for r in BR.without_lcsc(b) for d in r["Designator"].split(",")}
    assert found == known


def test_jlcpcb_model_and_package_match_the_bom_mpn_and_footprint():
    for board in BR.BOARDS:
        bad, unchecked = BR.package_mismatches(board)
        assert not bad, (board, bad)
        assert {u[0] for u in unchecked} <= {"C22438102", "C5369469", "C56202643"}, (
            unchecked
        )  # J601, PS401, J303: drawing


def test_unit_price_picks_the_break():
    breaks = [[1, 99, 0.02], [100, 299, 0.018], [300, -1, 0.015]]
    assert [BR.unit_price(breaks, q) for q in (15, 100, 450)] == [0.02, 0.018, 0.015]


def test_order_cost_for_15_plus_15():  # HW-016 §6: snapshot 16-12 + JLCPCB fees; PCB and shipping are ranges
    assert [round(BR.parts_cost(b)[0], 2) for b in ("power", "controller")] == [128.34, 56.03]
    assert [BR.parts_cost(b)[1] for b in ("power", "controller")] == [12, 9]  # extended lines
    assert [round(x) for x in BR.order_cost()] == [284, 379, 464, 561]


def test_hand_parts_for_15_sets():  # HW-016 §10: CES + TSW-07 + SATA, sourced prices 16-12
    cost, joints = BR.hand_parts_cost()
    assert round(cost, 2) == 150.94 and joints == 69
