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


SESSION = 8  # the controller's current session id in these tests


def _release(cfg, data, plan, ts, tol, sessions="current", current=SESSION):
    if sessions == "current":
        sessions = [SESSION] * len(plan)
    return V.verify_for_release(cfg, data, plan, 10, ts, tol, sessions, current)


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_release_requires_the_full_mask_plan(name):  # CA-57 (review PR #4): a shortened plan passed verify()
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    assert _release(cfg, data, masks, ts, tol) == []
    k = masks.index(0x3FE)  # single-open CH01
    partial, plan = data[:k] + data[k + 1 :], masks[:k] + masks[k + 1 :]
    assert V.verify(cfg, partial, plan, 10, ts, tol) == []  # the general comparator still supports partial plans
    # every negative case carries valid session tags, so it fails on the plan and nothing else
    assert _release(cfg, partial, plan, ts, tol) == ["missing masks: [1022]"]
    assert _release(cfg, [], [], ts, tol)  # empty
    dup = masks[:k] + [masks[k - 1]] + masks[k + 1 :]
    assert _release(cfg, data, dup, ts, tol)  # replaced by a duplicate
    rot = masks[1:] + masks[:1]
    assert _release(cfg, data[1:] + data[:1], rot, ts, tol) == ["plan must start with the all-off mask"]


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_release_requires_the_current_session(name):  # CA-58 (third review PR #4): session tags were optional
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    n = len(masks)
    bad = {
        "no tags": None,
        "empty tags": [],
        "unset tags": [None] * n,
        "mixed": [SESSION] * (n - 1) + [SESSION - 1],
        "complete but stale": [SESSION - 1] * n,
        "one tag short": [SESSION] * (n - 1),
    }
    for case, sessions in bad.items():
        assert _release(cfg, data, masks, ts, tol, sessions) == [
            "measurements are not all from the current test session"
        ], case
    for current in (None, ""):
        assert _release(cfg, data, masks, ts, tol, [current] * n, current) == ["no valid current session id"]


def test_centre_fed_rails_five_taps_per_side():  # HW-017 §6, review PR #4 (10P1S LOAD, 16 V DC)
    from thunderstruck import branch_currents as B

    i = B.string_current(16, 1)
    arms = [(i * (m & 31).bit_count(), i * (m >> 5).bit_count()) for m in range(1024)]
    assert max(max(a) for a in arms) == pytest.approx(139.885, abs=0.001)  # per rail half
    assert max(sum(a) for a in arms) == pytest.approx(279.77, abs=0.01)  # centre feed carries the full bank current


# --------------------------------------------------------------------------- third review PR #4 (O-33, S-16 split)
R_EACH = 1.2  # REQ params.Bank.r_each
P_RATED = 100.0  # REQ params.Bank.p_each_rated (nameplate)


@pytest.mark.parametrize(
    ("v0", "p0", "e", "t_above"),
    [(14.4, 172.8, 10_368.0, 32.82), (16.0, 213.33, 12_800.0, 45.46)],  # HW-001 §5 reference / worst case
)
def test_o33_single_cell_hicap_profile(v0, p0, e, t_above):  # HW-017 §7, reviewer pytest
    one = M.hicap_into_cells(v0, S.HICAP.c, R_EACH, p_rated=P_RATED)
    assert one["tau"] == pytest.approx(120.0)
    assert one["p0_per_resistor"] == pytest.approx(p0, abs=0.01)
    assert one["e_per_resistor"] == pytest.approx(e)
    assert one["t_above_rated"] == pytest.approx(t_above, abs=0.01)
    assert 2 * one["e_per_resistor"] == pytest.approx(0.5 * S.HICAP.c * v0**2)  # both resistors = 1/2 C V^2


@pytest.mark.parametrize("v0", [14.4, 16.0])
def test_o33_ten_cells_do_not_lower_the_initial_power(v0):  # route (b) gets no safety credit from t = 0
    one = M.hicap_into_cells(v0, S.HICAP.c, R_EACH, p_rated=P_RATED)
    ten = M.hicap_into_cells(v0, S.HICAP.c, R_EACH, p_rated=P_RATED, n_cells=10)
    assert ten["p0_per_resistor"] == one["p0_per_resistor"]  # same terminal voltage, same initial power
    assert ten["t_above_rated"] == pytest.approx(one["t_above_rated"] / 10)
    assert ten["e_per_resistor"] == pytest.approx(one["e_per_resistor"] / 10)


def test_resistor_verdict_is_not_a_path_verdict():  # SFMEA-001 S-16, S-27, S-28 (third review PR #4)
    assert M.residual_path_verdict(HICAP, 0.6, e_element_max=25_600) == "permitted"  # resistor only
    path_s27 = {"resistor": True, "RS101": False, "Q102 body diode": False}  # Q101 D-S short, gates off
    path_s28 = {"resistor": True, "D101 shorted": False, "copper RES_LO-PWR_B": False}  # FETs and RS101 bypassed
    for path in (path_s27, path_s28):
        assert M.residual_path_verdict_full("permitted", path) == "open"
        assert M.residual_path_verdict_full("permitted", dict.fromkeys(path, True)) == "permitted"
    assert M.residual_path_verdict_full("refused", dict.fromkeys(path_s27, True)) == "refused"
    assert M.residual_path_verdict_full("open", dict.fromkeys(path_s27, True)) == "open"


def test_body_diode_energy_bound_is_charge_times_vf():  # S-27: P(t) = I(t) * VF(I, T), VF from the datasheet
    q = M.hicap_into_cells(14.4, S.HICAP.c, R_EACH)["charge"]
    assert q == pytest.approx(2880.0)  # coulomb through the diode, at most
    assert M.diode_energy_bound(S.HICAP.c, 14.4, vf_max=1.0) == pytest.approx(2880.0)  # per volt of VF, illustration


def test_o33_heatsink_is_not_the_limit():  # HW-017 §7: 20.7 kJ into the 2.2 kg heatsink
    from thunderstruck import thermal

    assert thermal.adiabatic_rise(0.5 * S.HICAP.c * 14.4**2) == pytest.approx(10.5, abs=0.5)


# --------------------------------------------------------------------------- physical fault detection (Vincent 17-12)
def test_open_resistor_halves_the_module_current():  # HW-017 §7.1: wirewound fails open, not short
    v = 14.4
    assert M.module_resistor_state(v / (v / 0.6)) == "ok"
    assert M.module_resistor_state(v / (v / 1.2)) == "one-open"  # half the current
    assert M.module_resistor_state(float("inf")) == "open"
    assert M.module_resistor_state(0.85) == "drift"  # between the windows: trend and flag


def test_contact_drop_profile_needs_load_current_not_the_3_a_test():  # HW-017 §7.1, TS-CH11-11
    from thunderstruck import isolation_switch as I

    i_bank = M.bank_current_bounds_without_msp()["i_dc"]
    drops = [I.contact_drop(i_bank, r) for r in I.R_CONTACT_EXPLORE]
    assert drops == pytest.approx([0.014, 0.056, 0.140], abs=0.001)  # V across one pole at 279.8 A
    assert all(not I.mv_range_saturates(d) for d in drops)
    assert [I.contact_dissipation(i_bank, r) for r in I.R_CONTACT_EXPLORE] == pytest.approx([3.9, 15.7, 39.1], abs=0.1)
    assert I.resistance_resolution(3.0) == pytest.approx(32.6e-6, rel=0.01)  # too coarse at the 3 A topology test
    assert I.resistance_resolution(i_bank) == pytest.approx(0.35e-6, rel=0.01)  # fine at load current


# --------------------------------------------------------------------------- HW-018: reactive current, shunt vs LEM
S_BANK = 16.0 * 279.77  # VA, 16 V RMS into 10P1S without MSP (example operating point)


@pytest.mark.parametrize(("f", "deg"), [(50, 0.72), (1000, 14.1)])
def test_low_ohm_shunt_inductance_dominates_the_phase(f, deg):  # HW-018 §2: 2 nH over 50 uOhm (L is ASSUME)
    assert M.shunt_phase_deg(f, 2e-9, 50e-6) == pytest.approx(deg, abs=0.05)


def test_phase_error_turns_into_false_reactive_power():  # HW-018 §2
    assert M.reactive_error(S_BANK, M.shunt_phase_deg(50, 2e-9, 50e-6)) == pytest.approx(56.2, abs=0.5)
    assert M.sensor_phase_deg(50, 50e3) == pytest.approx(0.0573, abs=1e-4)  # 50 kHz bandwidth (ASSUME)
    assert M.reactive_error(S_BANK, M.sensor_phase_deg(50, 50e3)) == pytest.approx(4.5, abs=0.1)
    assert M.reactive_error(S_BANK, 1.0) == pytest.approx(78.1, abs=0.1)  # 1 degree at 4.5 kVA
    assert M.skew_phase_deg(50, 10e-6) == pytest.approx(0.18)  # 10 us between U and I already costs 0.18 deg


# --------------------------------------------------------------------------- HW-018 §5: busbar sized to the heatsink
R_BANK_MIN = 0.05719  # ohm, msp.bank_r_min(with_msp=False), 10P1S


@pytest.mark.parametrize(("p_cool", "i_rms"), [(77, 36.7), (100, 41.8)])
def test_cooling_limits_the_long_term_bank_current(p_cool, i_rms):  # Vincent 17-12: 77-100 W
    assert M.rms_current_from_cooling(p_cool, R_BANK_MIN) == pytest.approx(i_rms, abs=0.1)


@pytest.mark.parametrize(("area", "r_half_uohm"), [(16, 162), (25, 103), (48, 54)])
def test_busbar_half_stays_in_micro_ohms(area, r_half_uohm):  # 0.15 m per rail half (heatsink ~300 mm)
    assert M.busbar_resistance(area, 0.15) * 1e6 == pytest.approx(r_half_uohm, abs=1)


def test_25_mm2_is_enough_for_pulse_and_continuous():  # HW-018 §5
    assert M.busbar_pulse_rise(222, 10, 25) == pytest.approx(3.9, abs=0.1)  # start pulse, 10 s held flat
    assert M.busbar_pulse_rise(279.77, 10, 25) == pytest.approx(6.3, abs=0.1)  # worst case until the firmware stops
    i = M.rms_current_from_cooling(100, R_BANK_MIN)
    assert i**2 * M.busbar_resistance(25, 0.3) == pytest.approx(0.36, abs=0.01)  # W in a whole 0.3 m bar
    r_rail = M.busbar_resistance(25, 0.15)
    assert r_rail / 0.6 < 2e-4  # rail differences vs one 0.6 ohm cell: current sharing unaffected
