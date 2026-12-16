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
