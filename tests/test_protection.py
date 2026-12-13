"""TS-PROT-01..06 calculation references (lumped RL fault model, assumptions in params.FaultCase)."""

import math

import pytest

from thunderstruck import protection as pr
from thunderstruck.params import FaultCase


def test_available_short_circuit_current():  # TS-PROT-05
    # 12.8 V / (5 + 2 + 8 + 0.5 mOhm)
    assert pr.short_circuit_current() == pytest.approx(825.8, abs=0.1)
    assert pr.tau() == pytest.approx(64.5e-6, rel=1e-3)


def test_current_rise_is_inductance_limited():
    # starts at the pre-fault current and approaches i_sc with tau
    assert pr.current_at(0) == pytest.approx(26.7)
    assert pr.current_at(10 * pr.tau()) == pytest.approx(pr.short_circuit_current(), rel=1e-3)
    assert pr.time_to_threshold(50) == pytest.approx(1.91e-6, rel=1e-2)


def test_latency_converts_into_peak_current():  # TS-PROT-02
    chain = pr.TripChain()
    assert chain.total == pytest.approx(3.7e-6)
    i_pk = pr.peak_current(50, chain)
    assert 80 < i_pk < 100
    slow = pr.TripChain(filt=20e-6)  # trip taken after a 20 us anti-alias filter
    assert pr.peak_current(50, slow) > 2 * i_pk  # -> separate fast protection path (ADR-0004)


def test_clamp_energy_formula_with_assumed_voltage_only():  # TS-PROT-03, renamed after HDA-002 HDA2-04
    """Math regression only: 42 V is NOT the SMCJ26CA clamp at 100 A (datasheet: 42.1 V at 35.7 A)."""
    fc = FaultCase()
    assumed_v_clamp = 42.0
    e = pr.clamp_energy(100, assumed_v_clamp, fc)
    assert e == pytest.approx(0.5 * 1e-6 * 100**2 * 42 / (42 - 12.8))
    assert e < 0.01  # J; no claim about the TVS pulse rating follows from this (curve VERIFY)
    assert pr.clamp_time(100, 42, fc) == pytest.approx(3.42e-6, rel=1e-2)
    with pytest.raises(ValueError):
        pr.clamp_energy(100, 12.0, fc)


def test_drain_overshoot_from_local_stray_inductance():  # TS-PROT-04 (42 V: assumed clamp, see above)
    # 10 nH between TVS and MOSFET, 100 A switched off in 200 ns adds 5 V
    assert pr.drain_overshoot(42, 10e-9, 100, 200e-9) == pytest.approx(47.0)


def test_overshoot_at_the_rev_a_gate_off_time():  # HDA-002 HDA2-01: R102 (2.2 ohm) is a tuning part
    from thunderstruck.lc200_rev_a import gate_off_time

    t = gate_off_time()
    assert 10e-9 * 100 / t == pytest.approx(6.4, abs=0.1)
    assert 10e-9 * 240 / t == pytest.approx(15.3, abs=0.2)


def test_datasheet_clamp_point_does_not_cover_fault_currents():  # HDA2-04 / CA-36
    assert pr.clamp_point_covers(pr.SMCJ26CA_DATASHEET, 35.7)
    assert not pr.clamp_point_covers(pr.SMCJ26CA_DATASHEET, 100.0)
    assumed = pr.ClampPoint(42.0, 300.0, False, "assumption for arithmetic")
    assert not pr.clamp_point_covers(assumed, 100.0)


@pytest.mark.xfail(strict=True, reason="O-39: SMCJ26CA clamp above 35.7 A not characterised (prototype blocker)")
def test_selected_tvs_clamp_is_known_at_the_worst_trip_peak():
    from thunderstruck.params import WORST_CASE_FAULT

    i_pk = pr.peak_current(53.83, fc=WORST_CASE_FAULT, cold=True)
    assert pr.clamp_point_covers(pr.SMCJ26CA_DATASHEET, i_pk)


def test_gate_turnoff_time():  # TS-PROT-06 (separate fast-off gate resistor)
    t = pr.gate_turnoff_time(r_gate_off=2.0, r_sink=1.0, c_iss=10e-9, v_drive=12, v_plateau=5, q_gd=20e-9)
    assert t == pytest.approx(3 * 10e-9 * math.log(12 / 5) + 20e-9 * 3 / 5)
    assert t < 1e-6


def test_fuse_breaking_capacity_check():  # TS-PROT-05
    assert not pr.fuse_ok(2000)  # REVIEW-002 M2: was accepted against the nominal 826 A
    assert not pr.fuse_ok(4000)  # worst case through a cell 2.98 kA x 1.5 = 4.47 kA
    assert pr.fuse_ok(4500)
    assert not pr.fuse_ok(4500, bypass=True)  # central fuse: 4.87 kA x 1.5 = 7.3 kA
    assert pr.fuse_ok(7300, bypass=True)


def test_worst_case_uses_cold_minimum_path_resistance():  # TS-PROT-05 (review 09-12: 826 A is not worst case)
    from thunderstruck.params import WORST_CASE_FAULT

    assert pr.short_circuit_current(cold=True) > pr.short_circuit_current()
    # 14.6 V / (2.5 + 0.5 + 2x0.7 + 0.5 mOhm)
    assert pr.short_circuit_current(WORST_CASE_FAULT, cold=True) == pytest.approx(2979.6, abs=0.5)
    # shorter loop -> faster rise: same 3.7 us latency now ends well above 200 A
    assert pr.peak_current(50, fc=WORST_CASE_FAULT, cold=True) == pytest.approx(222, abs=1)  # REVIEW-002 M2
    assert pr.peak_current(50, fc=WORST_CASE_FAULT, cold=True) > pr.peak_current(50, fc=WORST_CASE_FAULT)


def test_external_bypass_is_outside_every_cell():  # TS-PROT-08
    from thunderstruck.params import WORST_CASE_FAULT

    # no MOSFET or shunt in the path: only source + cabling limit the current
    assert pr.bypass_short_circuit_current() == pytest.approx(12.8 / 7e-3)
    assert pr.bypass_short_circuit_current(WORST_CASE_FAULT) == pytest.approx(4866.7, abs=0.5)
    assert pr.bypass_short_circuit_current(WORST_CASE_FAULT) > pr.short_circuit_current(WORST_CASE_FAULT, cold=True)


def test_hicap_fault_current_with_assumed_esr():  # HDA-05 (ESR ASSUME until measured, O-32)
    from thunderstruck.params import HICAP

    fc = HICAP.fault_case()
    # 16 V / (2 + 0.5 + 2x0.7 + 0.5 mOhm) through a cell, 16 V / (2 + 0.5 mOhm) external bypass
    assert pr.short_circuit_current(fc, cold=True) == pytest.approx(3636, abs=1)
    assert pr.bypass_short_circuit_current(fc) == pytest.approx(6400)
    assert pr.peak_current(50, fc=fc, cold=True) == pytest.approx(239, abs=1)


def test_hicap_is_a_stiff_source_on_protection_time_scales():  # HDA-05: finite energy gives no breaking credit
    from thunderstruck.params import HICAP

    i = pr.bypass_short_circuit_current(HICAP.fault_case())
    assert pr.capacitor_droop(300, pr.TripChain().total, HICAP.c) < 1e-3  # trip chain: < 1 mV
    assert pr.capacitor_droop(i, 10e-3, HICAP.c) / HICAP.v_max < 0.025  # 10 ms at 6.4 kA: 2 %
    d = pr.capacitor_discharge(HICAP, r_path=0.0)
    assert d["overdamped"] and d["tau"] == pytest.approx(0.5) and d["i2t"] == pytest.approx(10.24e6)


def test_central_breaking_capacity_depends_on_hicap_esr():  # HDA-05, TS-PROT-08
    from dataclasses import replace

    from thunderstruck.params import HICAP, WORST_CASE_FAULT

    assert pr.esr_where_capacitor_dominates() == pytest.approx(2.79e-3, abs=0.01e-3)
    assert pr.required_central_breaking_capacity((WORST_CASE_FAULT,)) == pytest.approx(7300)
    assert pr.required_central_breaking_capacity((WORST_CASE_FAULT, HICAP.fault_case())) == pytest.approx(9600)
    measured_high = replace(HICAP, esr=4e-3).fault_case()  # if measured ESR >= 2.8 mOhm: battery dimensions
    assert pr.required_central_breaking_capacity((WORST_CASE_FAULT, measured_high)) == pytest.approx(7300)
