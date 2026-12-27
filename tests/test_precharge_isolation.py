"""ADR-0012/0013/0014, HW-005, HW-006: precharge path, isolation-switch monitoring, RCM vs IMD, RLC modes."""

import pytest

from thunderstruck import isolation_switch as I
from thunderstruck import msp
from thunderstruck import precharge as P
from thunderstruck import residual as R
from thunderstruck import rlc_modes as M
from thunderstruck.safety import MINUS, Condition


# --------------------------------------------------------------------------- precharge (ADR-0013)
def test_47_ohm_example_at_16_v_dc():
    assert P.short_circuit_current(16.0) == pytest.approx(0.340, abs=0.001)
    assert P.short_circuit_power(16.0) == pytest.approx(5.45, abs=0.01)
    assert P.continuous_short_ok(16.0)  # 5.4 W < 10 W example rating


def test_47_ohm_example_is_unusable_at_230_v():  # separate variant, separate dimensioning
    assert P.short_circuit_power(230.0) == pytest.approx(1125.5, abs=0.5)
    assert not P.continuous_short_ok(230.0)
    assert P.min_resistance_for(230.0, 10.0) == pytest.approx(5290)
    assert P.min_resistance_for(16.0, 10.0) == pytest.approx(25.6)


def test_precharge_energy_equals_stored_energy():
    assert P.charge_energy_in_resistor(10e-3, 16.0) == pytest.approx(1.28)
    assert P.time_to_fraction(10e-3, 0.95) == pytest.approx(3 * 0.47, rel=0.01)


def test_precharge_divider_classifies_downstream():
    r_bank = 0.0572
    v_exp = P.downstream_voltage(16.0, r_bank)
    assert v_exp == pytest.approx(0.0195, abs=0.0005)
    assert P.classify_downstream(16.0, v_exp, r_bank) == "expected"
    assert P.classify_downstream(16.0, 0.001, r_bank) == "short"


def test_precharge_cannot_resolve_one_missing_cell_in_10p1s():  # why it does not replace ADR-0010 verification
    v10 = P.downstream_voltage(16.0, 0.0572)
    v9 = P.downstream_voltage(16.0, 0.0572 * 10 / 9)
    assert v9 - v10 < 2.5e-3  # 2.2 mV: below the LC200 node-divider LSB (16.6 mV)


def test_precharge_does_not_shape_the_load_pulse_once_msp_is_closed():
    share = P.bypass_share_when_msp_closed(msp.STAGE.r_stage())
    assert share * msp.max_dc_current() < 5e-3  # A


def test_discharge_path():
    d = P.discharge(10e-3, 16.0, 10.0)
    assert d["tau"] == pytest.approx(0.1) and d["energy"] == pytest.approx(1.28) and d["p_peak"] == pytest.approx(25.6)


# --------------------------------------------------------------------------- isolation switch (HW-005)
def test_contact_drop_and_dissipation_over_the_exploration_range():
    lo, hi = I.R_CONTACT_EXPLORE[0], I.R_CONTACT_EXPLORE[-1]
    i = msp.max_dc_current()
    assert I.contact_drop(i, lo) == pytest.approx(0.0139, abs=0.0002)
    assert I.contact_drop(i, hi) == pytest.approx(0.139, abs=0.001)
    assert I.contact_dissipation(i, hi) == pytest.approx(38.7, abs=0.2)
    assert not I.mv_range_saturates(I.contact_drop(msp.max_ac_peak_current(), hi))


def test_resistance_resolution_and_why_dynamic_resistance():
    assert I.resistance_resolution(263) == pytest.approx(0.37e-6, abs=0.01e-6)
    assert I.resistance_resolution(10) == pytest.approx(9.77e-6, abs=0.01e-6)
    assert I.static_offset_error(10) == pytest.approx(2e-6)  # 20 uV thermo-EMF ASSUME
    r = 200e-6
    v1, v2 = 20e-6 + r * 50, 20e-6 + r * 250  # same offset at both points
    assert I.dynamic_resistance(v1, 50, v2, 250) == pytest.approx(r)
    with pytest.raises(ValueError):
        I.dynamic_resistance(v1, 50, v2, 50)


def test_contact_state_recognition():
    assert I.contact_state(0.05, 14.0, 250) == "closed"
    assert I.contact_state(13.9, 14.0, 0) == "open"
    assert I.contact_state(4.0, 14.0, 50) == "inconclusive"
    assert I.contact_state(0.0, 0.2, 0) == "no-source"
    assert I.contact_state(0.0, 14.4, 0) == "inconclusive"  # open with the far side charged: CA-65 counterexample


def test_welded_contact_needs_an_auxiliary_contact():
    assert I.welded_contact_suspected(True, 0.0, 14.0) is True
    assert I.welded_contact_suspected(True, 14.0, 14.0) is False
    assert I.welded_contact_suspected(None, 0.0, 14.0) is None


def test_intermittency_detector():
    r = [200e-6] * 20
    r[7] = 900e-6
    assert I.intermittency_events(r) == [7]


def test_bridge_leakage_with_one_shorted_resistor():
    # 2 x 1 MOhm per leg: 16 uA normal, 32 uA after one short; downstream 100 kOhm (cells OFF, ASSUME)
    assert I.bridge_leakage(22.6, 1e6, 2) == pytest.approx(11.3e-6)
    assert I.bridge_leakage(22.6, 1e6, 2, faulted_shorts=1) == pytest.approx(22.6e-6)
    assert I.downstream_voltage_via_bridge(22.6, 1e6, 1e5) == pytest.approx(2.05, abs=0.01)
    assert I.bridge_ok(22.6, 1e6, 2, 1e5, v_down_max=2.5, i_leak_max=50e-6)
    assert not I.bridge_ok(22.6, 1e6, 1, 1e5, v_down_max=2.5, i_leak_max=50e-6)  # single resistor: fault -> bridged


# --------------------------------------------------------------------------- RCM vs IMD (ADR-0012)
def test_floating_system_first_fault_gives_no_residual_current():
    floating = Condition(chassis_earthed=False, earthed_pole=MINUS)
    assert R.residual_after_frame_fault(10, 1, 0, floating) == "none"  # only the IMD can see it


def test_earthed_chassis_and_other_pole_gives_a_bolted_residual():
    earthed = Condition(chassis_earthed=True, earthed_pole=MINUS)
    assert R.residual_after_frame_fault(10, 1, 0, earthed) == "bolted"  # kA: MSP feed stage must interrupt


def test_mA_residual_at_full_current_needs_single_core_summation():
    assert R.required_rejection(6e-3, 280.0) == pytest.approx(2.14e-5, rel=0.01)
    assert R.dynamic_range_db(6e-3, 280.0) == pytest.approx(93.4, abs=0.1)
    assert R.two_sensor_difference_error(280.0, 1e-3) == pytest.approx(0.28)  # 0.1 % mismatch = 280 mA false


def test_capacitive_leakage_is_microamps_at_16_v():
    assert R.capacitive_leakage(16.0, 50.0, 10e-9) == pytest.approx(50.3e-6, rel=0.01)  # 10 nF ASSUME


# --------------------------------------------------------------------------- RLC modes and donor parts (ADR-0014)
def test_only_raw_is_the_starter_reference():
    assert [m for m in M.Mode if M.mode_allowed_for_starter_reference(m)] == [M.Mode.RAW]


def test_mode_time_constants():
    r = 0.0575
    assert M.rise_time_constant(M.Mode.RAW, r, 1e-6) == pytest.approx(17.4e-6, rel=0.01)
    assert M.rise_time_constant(M.Mode.INDUCTIVE, r, 1e-6, l_add=10e-6) == pytest.approx(191e-6, rel=0.01)
    assert M.rise_time_constant(M.Mode.CAPACITIVE, r, 1e-6, c_add=10e-3, r_src=2.5e-3) == pytest.approx(24e-6, rel=0.01)


def test_capacitive_mode_breaks_the_plain_kcl_balance():
    assert M.capacitor_current(10e-3, 1e3) == pytest.approx(10.0)  # 1 V/ms on 10 mF = 10 A that no cell carries


def test_inductive_mode_turnoff_energy():
    assert M.inductive_turnoff_energy(10e-6, 280.0) == pytest.approx(0.392)


def test_filter_corner():
    assert M.filter_corner(1.0, 1e-6) == pytest.approx(159155, rel=1e-4)


def test_donor_parts_refuse_unmeasured_values():
    for part in M.DONOR:
        with pytest.raises(M.Unmeasured):
            M.require_measured(part, "value")
    with pytest.raises(M.Unmeasured):
        M.inductor_usable_at(M.DONOR[0], 280.0)


def test_donor_inverter_magnetics_order_of_magnitude():
    assert M.inverter_rated_current(2500.0, 230.0) == pytest.approx(10.9, abs=0.1)  # vs 280 A bank current


def test_doc_numbers_met001_and_adr0013():
    assert I.RANGES.lsb(I.RANGES.mv_fs) == pytest.approx(97.7e-6, abs=0.1e-6)
    assert I.RANGES.lsb(I.RANGES.hv_fs) == pytest.approx(14.6e-3, abs=0.1e-3)
    assert P.short_circuit_current(230.0) == pytest.approx(4.89, abs=0.01)


def test_bridge_is_judged_on_magnitudes():  # A2-06 (AUDIT-002): -16 V passed where +16 V failed
    args = (1, 2, 1, 0.1, 0.01)
    assert I.bridge_ok(16, *args) == I.bridge_ok(-16, *args)
    assert not I.bridge_ok(-16, *args)


def test_frame_fault_with_a_conducting_bank():  # A2-06: the old code used all FETs OFF despite its docstring
    earthed = Condition(chassis_earthed=True, earthed_pole=MINUS)
    assert R.residual_after_frame_fault(5, 2, 1, earthed) == "limited"  # midpoint path once the first LOAD is on
    assert R.residual_after_frame_fault(5, 2, 1, earthed, fets_on=frozenset()) == "none"  # all OFF: old result
