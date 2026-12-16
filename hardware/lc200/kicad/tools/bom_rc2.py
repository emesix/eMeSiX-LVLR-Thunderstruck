#!/usr/bin/env python3
"""LC200 RC2 (power + controller): JLCPCB stock and price snapshot per BOM line (HW-015 §5).

    python3 hardware/lc200/kicad/tools/bom_rc2.py --fetch   # new snapshot (JLCPCB API, LCSC numbers only)
    python3 hardware/lc200/kicad/tools/bom_rc2.py           # availability table from the committed snapshots

The snapshot is the source for the tests (offline). Stock moves daily: re-fetch right before an order.
"""

import csv
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

RC2 = Path(__file__).resolve().parents[2] / "kicad-rc2"
BOARDS = {"power": "lc200_power", "controller": "lc200_ctrl"}
API = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
SETS = 15  # REQ (ADR-0015): 15 complete sets
MARGIN = 2.0  # ASSUME: stock must cover twice the order quantity (attrition, stock moving between quote and order)


def bom(board):
    with open(RC2 / board / "bom" / f"{BOARDS[board]}_bom_full.csv") as f:
        return list(csv.DictReader(f))


def snapshot_path(board):
    return RC2 / board / "bom" / f"{BOARDS[board]}_stock_jlcpcb.csv"


def fetch_one(lcsc):
    req = urllib.request.Request(
        API,
        data=json.dumps({"keyword": lcsc, "currentPage": 1, "pageSize": 5}).encode(),
        headers={"content-type": "application/json"},
    )
    hits = json.load(urllib.request.urlopen(req, timeout=20))["data"]["componentPageInfo"]["list"] or []
    return next((x for x in hits if x["componentCode"] == lcsc), None)


def fetch():
    for board in BOARDS:
        out = []
        for r in bom(board):
            if not r["LCSC"].strip() or r["DNP"].strip():
                continue
            c = fetch_one(r["LCSC"].strip())
            if c is None:
                out.append([r["LCSC"], r["MPN"], r["Footprint"], r["Qty"], r["Assembly"], "NOT_FOUND", 0, "", "", "[]"])
            else:
                tiers = sorted((p["startNumber"], p["endNumber"], p["productPrice"]) for p in c["componentPrices"])
                out.append([r["LCSC"], r["MPN"], r["Footprint"], r["Qty"], r["Assembly"], c["componentLibraryType"],
                            c["stockCount"], c["componentModelEn"], c["componentSpecificationEn"],
                            json.dumps(tiers)])  # fmt: skip
            time.sleep(0.25)
        with open(snapshot_path(board), "w", newline="") as f:
            f.write(f"# JLCPCB API {date.today().isoformat()}, USD\n")
            w = csv.writer(f)
            w.writerow(["LCSC", "MPN", "Footprint", "QtyPerBoard", "Assembly", "Library", "Stock",
                        "JlcModel", "JlcPackage", "PriceBreaks"])  # fmt: skip
            w.writerows(out)


def load(board):
    with open(snapshot_path(board)) as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return [{**r, "QtyPerBoard": int(r["QtyPerBoard"]), "Stock": int(r["Stock"])} for r in csv.DictReader(lines)]


def shortfalls(board, sets=SETS, margin=MARGIN):
    """Lines whose stock does not cover margin x the order quantity."""
    return [r for r in load(board) if r["Stock"] < r["QtyPerBoard"] * sets * margin]


PACKAGES = {  # JLCPCB package string -> KiCad footprint fragment it must contain
    "0603": "_0603_", "0805": "_0805_", "1206": "_1206_", "2512": "_2512_", "DO-214AC(SMA)": "D_SMA",
    "SMC(DO-214AB)": "D_SMC", "SOD-123": "SOD-123", "SOT-23": "SOT-23", "SOT-23-5": "SOT-23-5", "SOT-23-6": "SOT-23-6",
    "SOT-26": "SOT-23-6",
    "SOIC-8": "SOIC-8_", "SOIC-14": "SOIC-14_", "SOIC-16NB": "SOIC-16_3.9", "TSSOP-14": "TSSOP-14_",
    "VSSOP-8": "VSSOP-8_2.3x2", "LQFP-32(7x7)": "LQFP-32_7x7", "HSOF-8": "PG-HSOF-8", "3920": "BVS_3920",
}  # fmt: skip


def package_mismatches(board):
    """Lines whose JLCPCB model is not the BOM MPN, or whose JLCPCB package does not fit the footprint.
    Through-hole parts (package not in PACKAGES) are returned as 'unchecked' for a check by drawing (VERIFY)."""
    bad, unchecked = [], []
    for r in load(board):
        if r["MPN"].replace(" ", "") not in r["JlcModel"].replace(" ", ""):
            bad.append((r["LCSC"], "model", r["MPN"], r["JlcModel"]))
        frag = PACKAGES.get(r["JlcPackage"])
        if frag is None:
            unchecked.append((r["LCSC"], r["JlcPackage"], r["Footprint"]))
        elif frag not in r["Footprint"]:
            bad.append((r["LCSC"], "package", r["JlcPackage"], r["Footprint"]))
    return bad, unchecked


def without_lcsc(board):
    """Placed parts that have no LCSC number: availability to be checked by hand (VERIFY)."""
    return [r for r in bom(board) if not r["LCSC"].strip() and not r["DNP"].strip()]


# --- Order cost (HW-016 §6). JLCPCB assembly fees from https://jlcpcb.com/help/article/pcb-assembly-price
# (updated 2026-10-22, read 16-12-2026), economic PCBA. VERIFY at the quote: they change without notice.
PCBA_SETUP = 8.18  # VERIFY USD per board design per order
PCBA_STENCIL = 1.53  # VERIFY USD per board design
EXTENDED_FEE = 3.07  # VERIFY USD per unique extended part (the page does not say "unique"; ASSUME per line)
JOINT_FEE = 0.0016  # VERIFY USD per SMT joint
THT_JOINT_FEE, THT_ORDER_FEE = 0.0164, 3.58  # VERIFY USD: manual soldering of THT parts JLCPCB places (PS401)
# No sourced price for the bare boards and shipping (the quote page encrypts its requests): ranges, ASSUME
PCB_FAB = {"power": (60.0, 120.0), "controller": (5.0, 15.0)}  # ASSUME USD for 15 boards (2/1 oz 4L; 1 oz 2L)
SHIPPING = (30.0, 45.0)  # ASSUME USD, one shipment for both boards
VAT_NL = 0.21  # REQ Dutch import VAT (order > EUR 150, no IOSS)


def unit_price(breaks, qty):
    """Unit price (USD) for qty from a JLCPCB price-break list [[lo, hi, price], ...], hi = -1 open-ended."""
    for lo, hi, price in breaks:
        if qty >= lo and (hi == -1 or qty <= hi):
            return price
    raise ValueError(f"no price break for {qty}: {breaks}")


def parts_cost(board, sets=SETS):
    """(USD for `sets` boards, number of extended lines) for the parts JLCPCB places, from the snapshot."""
    total, extended = 0.0, 0
    for r in load(board):
        if r["Assembly"] != "JLCPCB":
            continue
        qty = r["QtyPerBoard"] * sets
        total += unit_price(json.loads(r["PriceBreaks"]), qty) * qty
        extended += r["Library"] == "expand"
    return total, extended


def assembly_fees(board, joints, tht_joints=0, sets=SETS):
    """JLCPCB economic PCBA fees (USD) for `sets` boards; joints = SMT joints per board (top paste pads)."""
    _, extended = parts_cost(board, sets)
    tht = (tht_joints * sets * THT_JOINT_FEE + THT_ORDER_FEE) if tht_joints else 0.0
    return PCBA_SETUP + PCBA_STENCIL + extended * EXTENDED_FEE + joints * sets * JOINT_FEE + tht


JOINTS = {
    "power": (324, 0),
    "controller": (140, 4),
}  # top paste pads of placed parts (pcbnew, 16-12), THT joints JLCPCB solders (PS401)


# Hand-soldered parts with a sourced price (HW-016 §10), USD per piece at qty 15, read 16-12-2026. VERIFY at the order.
HAND_PARTS = {
    "CES-107-01-S-D": (1, 4.077),  # samtec.com, J702A (the -L-D plating had no stock)
    "CES-106-01-S-D": (1, 3.494),  # samtec.com, J702B
    "TSW-107-07-L-D": (1, 0.926),  # samtec.com, J701A
    "TSW-106-07-L-D": (1, 1.168),  # samtec.com, J701B
    "SATA-019M-15PS1BY": (1, 0.3975),  # JLCPCB snapshot (C56202643), J303
}
HAND_JOINTS = 2 * (14 + 12) + 15 + 2  # B2B socket + header, SATA contacts + board-lock pegs, per set


def hand_parts_cost(sets=SETS):
    """(USD for the sourced hand parts of `sets` sets, joints per set). Labour is own work (HW-016 §10)."""
    return sum(n * price for n, price in HAND_PARTS.values()) * sets, HAND_JOINTS


def order_cost(sets=SETS):
    """(known USD, low USD, high USD, high incl. VAT USD) for `sets` power + controller boards."""
    known = sum(parts_cost(b, sets)[0] + assembly_fees(b, *JOINTS[b], sets=sets) for b in BOARDS)
    lo = known + sum(v[0] for v in PCB_FAB.values()) + SHIPPING[0]
    hi = known + sum(v[1] for v in PCB_FAB.values()) + SHIPPING[1]
    return known, lo, hi, hi * (1 + VAT_NL)


def main():
    for board in BOARDS:
        rows = load(board)
        print(f"--- {board}: {len(rows)} LCSC lines, need {SETS} sets x {MARGIN}")
        for r in shortfalls(board):
            print(f"  SHORT {r['LCSC']} {r['MPN']} stock {r['Stock']} need {r['QtyPerBoard'] * SETS * MARGIN:.0f}")
        bad, unchecked = package_mismatches(board)
        for b in bad:
            print("  MISMATCH", *b)
        for u in unchecked:
            print("  by drawing:", *u)
        for r in without_lcsc(board):
            print(f"  no LCSC: {r['Designator']} {r['Value']} ({r['Assembly']})")


if __name__ == "__main__":
    fetch() if "--fetch" in sys.argv else None
    main()
