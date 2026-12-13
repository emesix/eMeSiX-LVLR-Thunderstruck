"""HW-003 / ADR-0011: Main Switching PCB functional model (proposal; example values, no selection)."""

import pytest

from thunderstruck import msp
from thunderstruck.params import HICAP


def test_263_a_is_the_nominal_value_not_the_design_maximum():  # conflict C-05
    assert msp.nominal_dc_current() == pytest.approx(263, abs=0.5)
    assert msp.max_dc_current() == pytest.approx(278.1, abs=0.2)  # -5 % resistors, cold switches, MSP N=8
    assert msp.max_ac_peak_current() == pytest.approx(393.2, abs=0.3)  # 16 V RMS -> 22.6 V peak


def test_ch11_400_a_target_is_now_derived():  # O-31: +-400 A was 'not derived'
    assert msp.max_ac_peak_current() < 400 < 1.05 * msp.max_ac_peak_current()


def test_msp_insertion_changes_bank_current_by_under_one_percent():
    assert msp.max_dc_current() / (16 / msp.bank_r_min(with_msp=False)) > 0.99


def test_stage_losses_at_full_current_example_n8():
    i = msp.max_dc_current()
    assert msp.stage_loss(i) == pytest.approx(38.7, abs=0.2)  # per stage, hot, N = 8 (example)
    assert msp.hottest_fet_loss(i) == pytest.approx(3.48, abs=0.02)  # with 1.2 sharing factor (ASSUME)


def test_body_diode_conduction_is_distinguishable_from_on_state():
    v_on_max = msp.on_state_stage_voltage(msp.max_ac_peak_current())
    assert v_on_max == pytest.approx(0.197, abs=0.002)
    assert v_on_max < msp.STAGE.v_body_diode_min  # threshold window exists for the stage-VDS monitor
    assert msp.body_diode_loss(msp.max_dc_current()) > 200  # W: a half-driven stage must trip, not run


# --------------------------------------------------------------------------- conduction truth table
def test_back_to_back_stage_truth_table():
    s = msp.stage_conducts
    ok = (msp.OK, msp.OK)
    assert s((False, False), ok, +1) == "blocked" and s((False, False), ok, -1) == "blocked"
    assert s((True, True), ok, +1) == "channel"
    assert s((True, False), ok, +1) == "body-diode"  # a ON, b OFF: conducts one way through b's body diode
    assert s((True, False), ok, -1) == "blocked"
    assert s((False, True), ok, -1) == "body-diode"


def test_every_single_fet_fault_still_blocks_both_directions():  # the reason for two stages
    for f in msp.single_faults():
        assert msp.blocks_both_directions(f), f


def test_one_stage_alone_is_not_single_fault_safe():
    stage_short_a = msp.stage_conducts((False, False), (msp.SHORT, msp.OK), +1)
    assert stage_short_a == "body-diode"


def test_a_double_fault_can_conduct():  # outside the SFC; why latent faults must be found before arming
    assert not msp.blocks_both_directions({"feed.a": msp.SHORT, "ret.a": msp.SHORT})


@pytest.mark.parametrize("polarity", [+1, -1])
def test_dc_diagnosis_finds_every_fault_except_shorts_that_this_polarity_never_uses(polarity):
    latent = [f for f in msp.single_faults() if not msp.detected(f, polarity)]
    expect_b = "b" if polarity > 0 else "a"
    assert sorted(next(iter(f)) for f in latent) == sorted(f"{st}.{expect_b}" for st in msp.STAGES)
    assert all(next(iter(f.values())) == msp.SHORT for f in latent)
    for f in latent:  # latent but safe in this polarity, and found as soon as the other polarity is applied
        assert msp.system_conducts(msp.ALL_OFF, f, polarity) == "blocked"
        assert msp.detected(f, -polarity)


def test_ac_diagnosis_finds_every_single_fault():
    assert all(msp.detected(f, 0) for f in msp.single_faults())


def test_open_fault_is_fail_safe_and_detected():
    f = {"ret.b": msp.OPEN}
    assert msp.system_conducts(msp.ALL_ON, f, +1) == "blocked"
    assert msp.detected(f, +1) and msp.detected(f, -1)


# --------------------------------------------------------------------------- interlock
def test_interlock_default_is_off_and_every_input_is_necessary():
    assert not msp.interlock_permits({})
    full = dict.fromkeys(msp.INTERLOCK_INPUTS, True)
    assert msp.interlock_permits(full)
    for k in msp.INTERLOCK_INPUTS:
        assert not msp.interlock_permits({**full, k: False}), k


# --------------------------------------------------------------------------- downstream bypass
def test_msp_interrupts_a_downstream_bypass_below_600_a():
    r = msp.downstream_bypass_peak()
    assert r["i_sc"] == pytest.approx(4358, abs=2)
    assert r["i_peak"] == pytest.approx(536, abs=2)
    assert r["i_peak_per_fet"] < 70
    h = msp.downstream_bypass_peak(fc=HICAP.fault_case())
    assert h["i_peak"] == pytest.approx(547, abs=2)  # HiCap, ESR 2 mOhm ASSUME


def test_example_trip_threshold_clears_the_normal_ac_peak():
    assert msp.trip_above_normal_peak()
    assert not msp.trip_above_normal_peak(msp.MspTrip(i_trip=400.0))


def test_doc_numbers_hw003():  # HW-003 §3 and §9
    assert (2 * msp.stage_loss(msp.max_dc_current())) * 6.0 == pytest.approx(464, abs=3)  # ~0.5 kJ per 6 s pulse
    i_pk = msp.downstream_bypass_peak()["i_peak"]
    assert 0.5 * 0.3e-6 * i_pk**2 == pytest.approx(0.043, abs=0.001)  # loop energy before the source contribution
