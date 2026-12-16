"""LC200 RC2 fabrication package (HW-016): the files say what has to be ordered."""

import csv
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
