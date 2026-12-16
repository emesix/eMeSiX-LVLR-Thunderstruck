"""HW-017 / SFMEA-001: interface arithmetic for the main controller (model evidence only)."""

import math

import pytest

from thunderstruck import main_controller as M
from thunderstruck import verification as V

CA_IS3742_VIH = 2.0  # V, checked in tests/test_rc2_controller.py (CA-IS3742 datasheet)
I_CH11_PEAK = 400.0  # A, REQ TS-SYS-03
I_TOPO_SIGMA = V.Hardware().sigma_i  # A, TS-VER-07 (sigma ~ 40 mA)


def test_heartbeat_load_per_arm_and_total():  # HW-017 §4.2
    arm = M.HeartbeatArm()
    assert arm.r_load == pytest.approx(2.2e3)
    assert arm.i_source() == pytest.approx(1.5e-3, abs=0.01e-3)
    assert 2 * arm.i_source() == pytest.approx(3.0e-3, abs=0.01e-3)  # = test_rc2_controller (10 modules)


def test_heartbeat_series_resistor_budget():  # HW-017 §4.2: short-circuit protection vs a valid high
    arm = M.HeartbeatArm()
    r_max = arm.r_out_max(CA_IS3742_VIH)
    assert r_max == pytest.approx(1.1e3, rel=1e-3)  # nominal, no tolerances: the schematic needs margin below this
    r_out = 330.0  # example only
    assert arm.v_module_input(r_out) == pytest.approx(2.61, abs=0.01) and arm.v_module_input(r_out) > CA_IS3742_VIH
    assert arm.i_short(r_out) == pytest.approx(10e-3, abs=0.01e-3)  # shorted to SYS_GND or a low RS-485 line


@pytest.mark.parametrize(("r_shunt", "v_res", "v_fs"), [(50e-6, 2e-6, 20e-3), (100e-6, 4e-6, 40e-3)])
def test_ch11_single_shunt_needs_microvolt_resolution(r_shunt, v_res, v_fs):  # HW-017 §5, TS-VER-07
    assert M.shunt_signal(I_TOPO_SIGMA, r_shunt) == pytest.approx(v_res)
    assert M.shunt_signal(I_CH11_PEAK, r_shunt) == pytest.approx(v_fs)


def test_ch11_dynamic_range_is_80_db():  # HW-017 §5
    dr = M.dynamic_range(I_CH11_PEAK, I_TOPO_SIGMA)
    assert dr == pytest.approx(1e4)
    assert 20 * math.log10(dr) == pytest.approx(80.0)
