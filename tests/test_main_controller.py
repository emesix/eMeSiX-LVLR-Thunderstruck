"""HW-017 / SFMEA-001: interface arithmetic for the main controller (model evidence only)."""

import math

import pytest

from thunderstruck import main_controller as M
from thunderstruck import safety as S
from thunderstruck import topology as T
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


# --------------------------------------------------------------------------- review PR #4 (ChatGPT, 16-12)

LAB, BATTERY, HICAP = S.SOURCES


def _clean(p, s):
    ts = T.TestSetup()
    masks = T.structured_masks(10)
    cfg = V.expected_config(p, s)
    return cfg, masks, ts, [T.measure_raw(cfg, m, 10, ts) for m in masks]


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_verification_rejects_a_dead_or_offset_ch11(name):  # SFMEA-001 S-11/S-12 (reviewer counterexample)
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    assert V.verify(cfg, data, masks, 10, ts, tol) == []
    dead_u = [(c, (0.0, i)) for c, (_, i) in data]
    dead_i = [(c, (u, 0.0)) for c, (u, _) in data]
    offset_i = [(c, (u, i + 1.0)) for c, (u, i) in data]
    nan_i = [(c, (u, math.nan)) for c, (u, _) in data]
    for bad in (dead_u, dead_i, offset_i, nan_i):
        assert V.verify(cfg, bad, masks, 10, ts, tol)
    assert V.verify(cfg, data[:-1], masks, 10, ts, tol)  # incomplete set


def test_ch11_voltage_is_not_5_v_in_10p1s():  # HW-017 §5 correction: the source runs in CC at 3 A
    cfg, masks, ts, data = _clean(10, 1)
    u_all_on = data[masks.index(2**10 - 1)][1][0]
    assert u_all_on == pytest.approx(0.1827, abs=1e-4)


def test_bank_current_without_msp():  # HW-017 §6 (was 278/393 A, the with-MSP example)
    b = M.bank_current_bounds_without_msp()
    assert b["r_bank"] == pytest.approx(0.05719, abs=1e-5)
    assert b["i_dc"] == pytest.approx(279.77, abs=0.01)
    assert b["i_peak"] == pytest.approx(395.65, abs=0.01)
    assert b["i_peak_22v6"] == pytest.approx(395.17, abs=0.01)


def test_stuck_load_in_series_with_bypass():  # SFMEA-001 S-16: reviewer example, BYPASS shunt sees 0 A
    r_path = 0.6 + 0.6  # stuck LOAD cell (R in series) + inserted BYPASS resistor
    assert 16.0 / r_path == pytest.approx(13.33, abs=0.01)
    assert all(M.residual_path_verdict(src, r_path) == "permitted" for src in S.SOURCES)


def test_single_bypass_resistor_across_the_source():  # SFMEA-001 S-16, L-14 (449 W at 0.57 Ohm)
    assert M.residual_path_verdict(LAB, 0.6) == "permitted"  # current limited
    assert M.residual_path_verdict(BATTERY, 0.6) == "refused"  # no energy limit
    assert M.residual_path_verdict(HICAP, 0.6) == "open"  # O-33: refused until the pulse rating is qualified
    assert M.residual_path_verdict(HICAP, 0.6) == S.single_cell_string_verdict(HICAP)  # same rule


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_release_requires_the_full_mask_plan(name):  # CA-51 follow-up (review PR #4): a shortened plan passed verify()
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    assert V.verify_for_release(cfg, data, masks, 10, ts, tol, session_ids=[7] * len(masks)) == []
    k = masks.index(0x3FE)  # single-open CH01
    partial, plan = data[:k] + data[k + 1 :], masks[:k] + masks[k + 1 :]
    assert V.verify(cfg, partial, plan, 10, ts, tol) == []  # the general comparator still supports partial plans
    assert V.verify_for_release(cfg, partial, plan, 10, ts, tol)  # missing single-open
    assert V.verify_for_release(cfg, [], [], 10, ts, tol)  # empty
    dup = masks[:k] + [masks[k - 1]] + masks[k + 1 :]
    assert V.verify_for_release(cfg, data, dup, 10, ts, tol)  # replaced by a duplicate
    rot = masks[1:] + masks[:1]
    assert V.verify_for_release(cfg, data[1:] + data[:1], rot, 10, ts, tol)  # all-off not first
    assert V.verify_for_release(cfg, data, masks, 10, ts, tol, session_ids=[7] * 21 + [8])  # two sessions


def test_centre_fed_rails_five_taps_per_side():  # HW-017 §6, review PR #4 (10P1S LOAD, 16 V DC)
    from thunderstruck import branch_currents as B

    i = B.string_current(16, 1)
    arms = [(i * (m & 31).bit_count(), i * (m >> 5).bit_count()) for m in range(1024)]
    assert max(max(a) for a in arms) == pytest.approx(139.885, abs=0.001)  # per rail half
    assert max(sum(a) for a in arms) == pytest.approx(279.77, abs=0.01)  # centre feed carries the full bank current
