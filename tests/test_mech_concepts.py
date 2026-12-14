"""The OpenSCAD stack concept uses the same numbers as the Python models (ADR-0007: one parameter set)."""

import importlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware" / "lc200" / "kicad" / "tools"))
S = importlib.import_module("stack_study")
M = importlib.import_module("config_modes")
BR = importlib.import_module("bracket_rc2")
SCAD = (ROOT / "hardware/lc200/mech/concepts/lc200-rc2-stack-concept.scad").read_text()


def scad(name: str) -> float:
    return float(re.search(rf"\b{name} = ([\d.]+);", SCAD).group(1))


def test_concept_matches_the_models():
    assert scad("GAP") == S.HEIGHT["board_gap"][0]
    assert scad("BOARD_L") == BR.BOARD_L and scad("BOARD_W") == BR.BOARD_W
    assert scad("BRIDGE_PITCH") == M.BRIDGE_PITCH
    assert scad("BARRIER_Y") == M.BARRIER_Y and scad("BARRIER_GAP") == M.BARRIER_GAP
    assert scad("COLLAR_D") == M.SOCKET_COLLAR_D
    assert scad("Z_PWR") == pytest.approx(sum(S.HEIGHT[k][0] for k in ("pair_profile", "gap_under_power_board")))
    assert "L = [25.0, 73.0]" in SCAD and tuple(M.TERMINALS["L"]) == (25.0, 73.0)
    assert "A = [32.5, 24.5]" in SCAD and tuple(M.TERMINALS["A"]) == (32.5, 24.5)
