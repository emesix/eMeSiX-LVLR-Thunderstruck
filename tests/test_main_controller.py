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


def _release(cfg, data, plan, ts, tol, sessions="current", current=SESSION, acked="plan", scale="ok", n=10):
    if sessions == "current":
        sessions = [SESSION] * len(plan)
    if acked == "plan":
        acked = list(plan)
    if scale == "ok":
        scale = (ts.v_set, ts.v_set)  # CH11 U and the independent V1 agree
    return V.verify_for_release(cfg, data, plan, n, ts, tol, sessions, current, acked, scale)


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


def test_resistor_verdict_is_not_a_path_verdict():  # SFMEA-001 S-16, S-27, S-28; CA-59, CA-68
    assert M.residual_path_verdict(HICAP, 0.6, e_element_max=25_600) == "permitted"  # resistor only
    path_s27 = {"resistor", "RS101", "Q102 body diode"}  # Q101 D-S short, gates off
    path_s28 = {"resistor", "D101 shorted", "copper RES_LO-PWR_B"}  # FETs and RS101 bypassed
    for path in (path_s27, path_s28):
        assert M.residual_path_verdict_full("permitted", {"resistor": True}, path) == "open"  # partial input
        weak = sorted(path - {"resistor"})[0]
        assert M.residual_path_verdict_full("permitted", dict.fromkeys(path, True) | {weak: False}, path) == "open"
        assert M.residual_path_verdict_full("permitted", dict.fromkeys(path, True), path) == "permitted"
    assert M.residual_path_verdict_full("permitted", {}, path_s27) == "open"  # empty input (fourth review)
    assert M.residual_path_verdict_full("permitted", {"resistor": True}, set()) == "open"  # profile names nothing
    assert M.residual_path_verdict_full("refused", dict.fromkeys(path_s27, True), path_s27) == "refused"
    assert M.residual_path_verdict_full("open", dict.fromkeys(path_s27, True), path_s27) == "open"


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


# --------------------------------------------------------------------------- fourth review PR #4 (HW-019)
def test_review4_examples():  # reviewer pytest: timing, data rate, bias, RLC current
    for f, ns in [(10_000, 277.78), (100_000, 27.78)]:
        dt = 1 / (360 * f)
        assert M.skew_phase_deg(f, dt) == pytest.approx(1)
        assert dt * 1e9 == pytest.approx(ns, abs=0.01)
    assert 7 * 2 * 10 * 100_000 == 14_000_000  # 7 ch x 2 bytes x 10 bit (8N1) x 100 kS/s: 14 Mbit/s raw
    r = M.bank_current_bounds_without_msp()["r_bank"]
    assert 40**2 * r == pytest.approx(91.5, abs=0.01)  # W in the resistors
    assert math.hypot(40, 20) == pytest.approx(44.72, abs=0.01)  # A RMS in the feed with 20 A in quadrature
    assert 40 < M.rms_current_from_cooling(100, r) < math.hypot(40, 20)  # the cooling bound is not a feed bound


@pytest.mark.parametrize(("n_term", "mv", "ok"), [(2, 235.7, True), (3, 161.0, False)])
def test_third_arm_breaks_the_failsafe_bias(n_term, mv, ok):  # CA-64: 3.3 V, 2 x 390 ohm (RA-001 R6)
    v = M.failsafe_bias(3.3, 390, n_term)
    assert v * 1e3 == pytest.approx(mv, abs=0.1)
    assert (v > 0.200) is ok  # SP3485 receiver threshold (test_rc2_controller)


def test_masks_and_r3_never_switch_reactive_cells():  # CA-62
    roles = {i: M.RES for i in range(10)} | {10: M.CAP, 11: M.IND}
    assert M.command_mask(roles, set(range(12))) == set(range(10))  # generic all-on
    assert M.command_mask(roles, set(range(12)), frozenset({10})) == set(range(11))  # explicitly allowed CAP
    assert M.command_mask(roles, {12}) == set()  # unknown module
    assert len(V.structured_masks(10)) == 22  # the release plan stays on the ten RES positions


ARMS = {"A", "B", "C"}


def _acks(arms):
    return {(a, m) for a, mods in arms.items() for m in (mods or [])}


@pytest.mark.parametrize("extra", [[], [10], [10, 11]])
def test_heartbeat_restore_needs_every_reachable_module(extra):  # S-26 on all arms, CA-62
    arms = {"A": [0, 1, 2, 3, 4], "B": [0, 1, 2, 3, 4], "C": extra}
    acks = _acks(arms)
    assert M.heartbeat_restore_allowed(ARMS, arms, acks)
    if extra:
        assert not M.heartbeat_restore_allowed(ARMS, arms, acks - {("C", extra[0])})  # RLC cell outside profile
    assert not M.heartbeat_restore_allowed(ARMS, arms | {"C": None}, acks)  # unknown arm


def test_heartbeat_restore_compares_against_the_configured_arms():  # CA-69, review 5
    arms = {"A": [0, 1], "B": [0, 1], "C": []}
    acks = _acks(arms)
    assert M.heartbeat_restore_allowed(ARMS, arms, acks)  # C proven empty
    assert not M.heartbeat_restore_allowed(ARMS, {"A": [0, 1], "B": [0, 1]}, acks)  # C missing from discovery
    assert not M.heartbeat_restore_allowed(ARMS, {}, set())  # empty dictionary
    assert not M.heartbeat_restore_allowed(set(), {}, set())  # no configuration
    assert not M.heartbeat_restore_allowed(ARMS, arms | {"D": []}, acks)  # arm that does not exist
    assert not M.heartbeat_restore_allowed(ARMS, arms, acks - {("B", 1)})  # one acknowledgement missing
    # address 1 on B is not address 1 on A (TS-ID-08)
    assert not M.heartbeat_restore_allowed(ARMS, arms, {("A", 0), ("B", 0), ("B", 1)})


def test_cap_close_needs_a_valid_measured_step():  # CA-63
    assert M.cap_close_allowed(0.5, 0.6, 5.0)
    assert not M.cap_close_allowed(14.4, 0.6, 5.0)  # charged C across the closing path: 24 A
    assert not M.cap_close_allowed(None, 0.6, 5.0)  # no reading after reset or patch
    assert not M.cap_close_allowed(float("nan"), 0.6, 5.0)
    for r, i in [
        (math.inf, 5.0),
        (0.6, math.inf),
        (None, 5.0),
        (0.6, None),
        (math.nan, 5.0),
        (0.6, math.nan),
        (0.0, 5.0),
        (-0.6, 5.0),
        (0.6, 0.0),
        (0.6, -5.0),
    ]:
        assert not M.cap_close_allowed(14.4, r, i), (r, i)  # CA-70: profile limits finite and positive
    assert M.bleed_time(0.01, 1e3, 16.0, 1.0) == pytest.approx(27.7, abs=0.1)  # example 10 mF, 1 kOhm (ASSUME)


def test_25_mm2_still_fine_with_two_rlc_cells():  # HW-018 §5 RLC note: no bigger rail needed
    i = math.hypot(M.rms_current_from_cooling(100, R_BANK_MIN), 2 * 28.0)  # 2 RLC cells at 28 A (VM-001 C-1)
    assert i == pytest.approx(69.9, abs=0.1)
    assert i**2 * M.busbar_resistance(25, 0.3) == pytest.approx(1.0, abs=0.05)  # W in a whole bar


# --- HW-020 part 2 -----------------------------------------------------------------------------------------------
ARM_I_WORST = 0.55  # REQ HW-010 §2a: worst case per arm of 1-in-5


def test_arm_switch_current_limit_stays_above_the_worst_arm():  # HW-020 §5.3, sixth review
    assert M.hss_r_ilim(1.0) == pytest.approx(2466, abs=1)
    lo = M.hss_limit_band(2.49e3 * 1.01)[0]  # cold tolerance plus R_ILIM +1 %
    hi = M.hss_limit_band(2.49e3 * 0.99)[1]
    assert (lo, hi) == pytest.approx((0.706, 1.2805), abs=0.001)
    assert lo > ARM_I_WORST  # static comparison only; the accuracy holds for overloads > 1.5 x setting (§6.5 note 3)
    assert 4 * hi > 5.0  # A2-02: four switches at their high corner exceed a 5 A AUX supply; selectivity is open


def test_imon_divider_separates_fault_from_any_linear_reading():  # HW-020 §5.3, sixth review: 390/680 from RC2
    r_top, r_bot = 390.0, 680.0
    lin_max = 4.0 * r_bot * 1.01 / (r_bot * 1.01 + r_top * 0.99)  # VIMON(lin) top, divider high
    fault_min = 4.3 * r_bot * 0.99 / (r_bot * 0.99 + r_top * 1.01)  # VIMON(H) bottom, divider low
    fault_max = M.imon_fault_adc_voltage(r_top * 0.99, r_bot * 1.01)
    assert (lin_max, fault_min, fault_max) == pytest.approx((2.561, 2.713, 3.137), abs=0.001)
    assert lin_max < fault_min < fault_max < 3.3 * 0.985  # LMR38010 PFM rail low end (SNVSC73B §7.6: -1.5 %)
    assert M.imon_adc_voltage(ARM_I_WORST, r_top, r_bot) == pytest.approx(0.748, abs=0.001)
    assert 3.3 / 4096 * M.HSS_K_IMON / r_bot == pytest.approx(0.592e-3, abs=1e-6)  # A per ADC count
    hi = M.hss_limit_band(2.49e3 * 0.99)[1]
    assert hi / (M.HSS_K_IMON * 0.97) * (r_top + r_bot) * 1.01 < 4.0  # inside VIMON(lin) at the top of the band


def test_mcb_3v3_budget_and_24v_input():  # HW-020 §5.1
    loads = {
        "mcu": 30e-3,  # ASSUME: DS13560 table 28 gives 9.7 mA max core at 64 MHz; margin for USB, GPIO, ADC
        "rs485": 4 * 40e-3,  # ASSUME as lc200_rev_a i_tx: 4 SP3485 all driving a doubly terminated segment
        "bias": 4 * 3.3 / (2 * 390 + 60),  # one failsafe-bias network per segment (390 Ohm, test above)
        "heartbeat": 3 * M.HeartbeatArm().i_source(330.0),
        "leds_logic": 15e-3,  # ASSUME
    }
    i = M.rail_budget(loads)
    assert i == pytest.approx(0.224, abs=0.002)
    assert i < 0.5 * 1.0  # LMR38010: 1 A, keep 50 % margin
    assert M.buck_input_current(3.3, i, 24.0, 0.80) == pytest.approx(0.0385, abs=0.0005)  # efficiency ASSUME


def test_heartbeat_output_has_datasheet_margin_with_150_ohm():  # HW-020 §5.4, sixth review (330 Ohm had none)
    arm = M.HeartbeatArm()
    voh_guaranteed = 2.4  # VERIFY checked: SN74LVC08A VOH at VCC 3 V, IOH -12 mA, to 85 degC (SCAS283W §5.7)
    assert M.hb_buffer_voltage_needed(CA_IS3742_VIH, 330.0, arm) == pytest.approx(2.541, abs=0.001)  # > 2.4: no
    need = M.hb_buffer_voltage_needed(CA_IS3742_VIH, 150.0, arm)
    assert need == pytest.approx(2.357, abs=0.001) and need < voh_guaranteed  # 43 mV left for the SYS_GND drop
    assert 3.3 / (150.0 * 0.99) < 24e-3  # short to SYS_GND inside the 24 mA rating


# --- AUDIT-002 (review PR #4, 18-12): release gate, identities, invalid input --------------------------------------
REL_MSG = "release needs exactly the 10 RES positions in an allowed standard network"


def test_release_needs_exactly_ten_res_positions():  # A2-04
    cfg, masks, ts, data = _clean(1, 10)
    tol = V.Tolerance()
    nine = V.expected_config(9, 1)
    m9 = T.structured_masks(9)
    d9 = [T.measure_raw(nine, m, 9, ts) for m in m9]
    assert _release(nine, d9, m9, ts, tol, n=9) == [REL_MSG]  # 9 RES with 20 masks
    empty = T.Config(None, ())
    assert _release(empty, [T.measure_raw(empty, 0, 0, ts)], [0], ts, tol, n=0) == [REL_MSG]  # empty bank
    assert _release(nine, data, masks, ts, tol) == [REL_MSG]  # 10 slots, only 9 in the net
    assert "no valid current session id" in _release(cfg, data, masks, ts, tol, sessions=[b""] * 22, current=b"")


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_release_binds_each_record_to_the_acknowledged_mask(name):  # A2-04: 90/420 substitutions in 1P10S
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    k = masks.index(1)
    acked = masks[:k] + [511] + masks[k + 1 :]  # module set 511 although 1 was requested
    sub = data[:k] + [T.measure_raw(cfg, 511, 10, ts)] + data[k + 1 :]
    assert _release(cfg, sub, masks, ts, tol, acked=acked) == ["acknowledged masks do not match the requested plan"]
    assert _release(cfg, data, masks, ts, tol, acked=None) == ["acknowledged masks do not match the requested plan"]


@pytest.mark.parametrize("name", list(V.STANDARD))
def test_release_needs_an_independent_scale_point(name):  # A2-05: CH11 at 0.94 x U passed all four configurations
    cfg, masks, ts, data = _clean(*V.STANDARD[name])
    tol = V.Tolerance()
    scaled = [(cells, (u * 0.94, i)) for cells, (u, i) in data]
    assert V.verify(cfg, scaled, masks, 10, ts, tol) == []  # the comparison alone cannot see a common gain error
    msg = ["no valid independent scale reference for CH11"]
    assert _release(cfg, scaled, masks, ts, tol, scale=(ts.v_set * 0.94, ts.v_set)) == msg
    for bad in (None, (math.nan, 1.0), (0.0, 0.0), (-1.0, -1.0), (1.0,)):
        assert _release(cfg, data, masks, ts, tol, scale=bad) == msg, bad


def test_heartbeat_restore_refuses_a_duplicate_address():  # A2-04
    arms = {"A": [1, 1], "B": [], "C": []}
    assert not M.heartbeat_restore_allowed(ARMS, arms, {("A", 1)})


def test_path_verdict_needs_a_real_bool():  # A2-03
    assert M.residual_path_verdict_full("permitted", {"copper": "False"}, {"copper"}) == "open"
    assert M.residual_path_verdict_full("permitted", {"copper": 1}, {"copper"}) == "open"
    assert M.residual_path_verdict_full("permitted", {"copper": True}, {"copper"}) == "permitted"


def test_invalid_readings_never_pass():  # A2-05
    assert not S.arm_voltage_ok(0, -1, 1)  # negative RMS
    assert not S.arm_voltage_ok(math.nan, 0, 0)
    assert pytest.approx(22.627, abs=0.001) == S.V_PEAK_MAX  # unrounded sqrt(2) x 16 V; "22.6 V" is a label
    assert S.arm_voltage_ok(0, 16, 22.62) and not S.arm_voltage_ok(0, 16, 22.63)
    cfg = V.expected_config(10, 1)
    cells, _ = T.measure_raw(cfg, 1023, 10)
    assert T.balance_violations(cfg, cells, (math.nan, math.nan)) == ["invalid measurement (non-finite value)"]


def test_o33_energy_after_stop_with_one_stuck_branch():  # A2-03 (AUDIT-002), ideal ohmic limit, 200 F
    c = 200.0
    assert M.stop_energy_per_resistor(c, 14.4, v_stop=0.0) == pytest.approx(1036.8)  # all ten share to zero
    assert M.stop_energy_per_resistor(c, 14.4, v_stop=9.0) == pytest.approx(631.8 + 4050.0)  # healthy stop at 9 V
    assert M.stop_energy_per_resistor(c, 14.4, n_branches=1) == pytest.approx(10368.0)  # stuck from the start
    assert M.stop_energy_per_resistor(c, 16.0, n_branches=1) == pytest.approx(12800.0)
    assert 0.5 * c * 9.0**2 == pytest.approx(8100.0)  # still stored at 9 V


def test_two_healthy_pairs_can_overload_the_shared_heatsink():  # A2-03, S-16
    p_pair = 12.6**2 / 2.4  # stuck LOAD + BYPASS: 12.6 V over 1.2 Ohm, half per pair
    assert p_pair == pytest.approx(66.15)
    assert not M.shared_sink_ok([p_pair, p_pair], 100.0) and not M.shared_sink_ok([p_pair, p_pair], 77.0)
    assert M.min_test_interval(11.21e3, 100.0) == pytest.approx(112.1)  # AUDIT-002 p.3: lower bound, not safe
    assert M.min_test_interval(11.21e3, 77.0) == pytest.approx(145.6, abs=0.1)


def test_fase0_pulse_energy_per_fet():
    """HW-017 §10.1: 200 A for 4 s (REQ, Vincent 18-12) through one SOT-227 FET.

    R_DS(on) 2.3 mOhm is from the LCSC listing (VERIFY); the factor 2 for a hot die is ASSUME.
    """
    i, t, r_hot = 200.0, 4.0, 2 * 2.3e-3
    assert i**2 * 2.3e-3 == pytest.approx(92.0)
    assert i**2 * r_hot * t == pytest.approx(736.0)  # "orde 0,7 kJ"


def test_fase0_two_pole_path_and_terminal_limit():
    """HW-017 §10.1: two IXFN420N10T in series; values via ChatGPT from the datasheet (not seen by me)."""
    i, r_max, i_terminal_rms = 200.0, 2.3e-3, 200.0
    assert i <= i_terminal_rms  # exactly at the terminal limit, no margin
    assert 2 * r_max * i == pytest.approx(0.92)


def test_fase0_relay_coil_current():
    # HW-017 §10.1: listing value 24 V / 2.4 W coil (VERIFY); AO3400A is far above this.
    p_coil, u_coil = 2.4, 24.0
    assert p_coil / u_coil == pytest.approx(0.1)
