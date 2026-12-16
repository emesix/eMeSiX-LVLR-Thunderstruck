"""LC200 RC2 fabrication package (HW-016): the files say what has to be ordered."""

import csv
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
import fab_rc2 as F  # noqa: E402

FAB = F.RC2 / "fab"


@pytest.mark.parametrize("board", sorted(F.BOARDS))
def test_job_file_states_the_copper_weights(board):  # HW-015 §3 / A-3: 2 oz outer, 1 oz inner on the power board
    z = FAB / board / f"lc200-rc2-{board}_gerber.zip"
    assert F.job_copper(z) == F.COPPER[board]


def test_power_board_is_2_oz_outer_1_oz_inner():
    assert F.COPPER["power"] == {"F.Cu": 0.070, "In1.Cu": 0.035, "In2.Cu": 0.035, "B.Cu": 0.070}


@pytest.mark.parametrize("board", sorted(F.BOARDS))
def test_cpl_is_top_side_only(board):  # HW-016 §5: single-sided assembly (economic PCBA)
    with open(FAB / board / f"lc200-rc2-{board}_cpl_jlcpcb.csv") as f:
        assert {row["Layer"] for row in csv.DictReader(f)} == {"Top"}


PAD1 = {"LED_0603_1608Metric": 0.7875, "D_SOD-123": 1.65, "D_SMA": 2.0, "D_SMC": 3.4}  # KiCad: pad 1 (K) at -x


def _rows(board, kind):
    with open(FAB / board / f"lc200-rc2-{board}_{kind}.csv") as f:
        return {r["Designator"]: r for r in csv.DictReader(f)}


@pytest.mark.parametrize("board", sorted(F.BOARDS))
def test_cpl_rotation_puts_the_cathode_on_the_cathode_copper(board):  # HW-016 F-4: LED polarity in the assembly file
    cpl, pol = _rows(board, "cpl_jlcpcb"), _rows(board, "polarity")
    diodes = [r for r in pol.values() if r["Mark"] == "cathode"]
    assert diodes
    for r in diodes:
        c = cpl[r["Designator"]]
        rot = math.radians(float(c["Rotation"]))
        d = PAD1[r["Footprint"]]
        x = float(c["Mid X"].removesuffix("mm")) - d * math.cos(rot)
        y = float(c["Mid Y"].removesuffix("mm")) - d * math.sin(rot)
        assert (x, y) == (pytest.approx(float(r["X"]), abs=0.01), pytest.approx(float(r["Y"]), abs=0.01))


def test_led_and_diode_polarity_nets():  # anode on 3V3_ISO, cathode to the series resistor / the protected node
    leds = {**_rows("power", "polarity"), **_rows("controller", "polarity")}
    for ref in ("LED501", "LED601", "LED602"):
        assert leds[ref]["Net"].endswith("_K") and leds[ref]["AnodeNet"] == "3V3_ISO"
    assert leds["DZ101"]["Net"] == "GATE"  # zener clamps the gate
    assert leds["D401"]["Net"] == "12V_ISO"  # TVS cathode on the positive rail
