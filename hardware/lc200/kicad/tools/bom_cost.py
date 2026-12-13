#!/usr/bin/env python3
"""LC200 rev. A part cost per board from JLCPCB price breaks (HW-007 §9).

    python3 hardware/lc200/kicad/tools/bom_cost.py --fetch   # new snapshot from the JLCPCB API (network)
    python3 hardware/lc200/kicad/tools/bom_cost.py           # cost table from the committed snapshot

Prices are USD, JLCPCB assembly prices on the snapshot date. The snapshot is the source; the tests read it offline.
Order fees (extended-part loading fee, setup, PCB, shipping) are ESTIMATES: check them in the JLCPCB quote.
"""

import csv
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

KICAD = Path(__file__).resolve().parents[1]
BOM = KICAD / "bom" / "lc200_bom_full.csv"
SNAPSHOT = KICAD / "bom" / "lc200_prices_jlcpcb.csv"
API = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"

# ESTIMATE per order (USD), not from the API: check in the JLCPCB quote before ordering
EXTENDED_FEE = 3.0  # per unique extended part
ASSEMBLY_FIXED = (10.0, 25.0)  # setup + stencil
PCB_4L = {2: (20.0, 40.0), 10: (30.0, 50.0), 20: (45.0, 70.0)}  # 4 layers, 50 x 107 mm (min. 5 boards)
PER_BOARD_EXTRA = (0.5, 1.0)  # solder joints
SHIPPING = {2: (20.0, 30.0), 10: (25.0, 35.0), 20: (30.0, 40.0)}  # incl. VAT on small parcels


def jlc_rows():
    with open(BOM) as f:
        return [r for r in csv.DictReader(f) if r["LCSC"] and not r["DNP"] and r["Assembly"] == "JLCPCB"]


def fetch():
    out = []
    for r in jlc_rows():
        req = urllib.request.Request(
            API,
            data=json.dumps({"keyword": r["LCSC"], "currentPage": 1, "pageSize": 5}).encode(),
            headers={"content-type": "application/json"},
        )
        hits = json.load(urllib.request.urlopen(req, timeout=20))["data"]["componentPageInfo"]["list"]
        c = next(x for x in hits if x["componentCode"] == r["LCSC"])
        tiers = sorted((p["startNumber"], p["endNumber"], p["productPrice"]) for p in c["componentPrices"])
        out.append([r["LCSC"], r["MPN"], r["Qty"], c["componentLibraryType"], c["stockCount"], json.dumps(tiers)])
        time.sleep(0.25)
    with open(SNAPSHOT, "w", newline="") as f:
        f.write(f"# JLCPCB API {date.today().isoformat()}, USD\n")
        w = csv.writer(f)
        w.writerow(["LCSC", "MPN", "QtyPerBoard", "Library", "Stock", "PriceBreaks"])
        w.writerows(out)


def load():
    with open(SNAPSHOT) as f:
        lines = [ln for ln in f if not ln.startswith("#")]
    return [
        {
            **r,
            "QtyPerBoard": int(r["QtyPerBoard"]),
            "Stock": int(r["Stock"]),
            "PriceBreaks": json.loads(r["PriceBreaks"]),
        }
        for r in csv.DictReader(lines)
    ]


def unit_price(breaks, n):
    for start, end, price in breaks:
        if start <= n and (end == -1 or n <= end):
            return price
    return breaks[0][2]  # below the first break: first price


def parts_per_board(parts, boards):
    return sum(p["QtyPerBoard"] * unit_price(p["PriceBreaks"], p["QtyPerBoard"] * boards) for p in parts)


def extended_count(parts):
    return sum(1 for p in parts if p["Library"] == "expand")


def order_estimate(parts, boards):
    """(low, high) USD per board including the estimated order fees."""
    fixed = extended_count(parts) * EXTENDED_FEE
    lo = parts_per_board(parts, boards) * boards + fixed + ASSEMBLY_FIXED[0] + PCB_4L[boards][0] + SHIPPING[boards][0]
    hi = parts_per_board(parts, boards) * boards + fixed + ASSEMBLY_FIXED[1] + PCB_4L[boards][1] + SHIPPING[boards][1]
    lo += PER_BOARD_EXTRA[0] * boards
    hi += PER_BOARD_EXTRA[1] * boards
    return lo / boards, hi / boards


def main():
    if "--fetch" in sys.argv:
        fetch()
    parts = load()
    print(f"{len(parts)} JLCPCB lines, {extended_count(parts)} extended")
    for n in PCB_4L:
        lo, hi = order_estimate(parts, n)
        print(f"{n:3d} boards: parts {parts_per_board(parts, n):6.2f} USD/board, estimate {lo:.0f}-{hi:.0f} USD/board")


if __name__ == "__main__":
    main()
