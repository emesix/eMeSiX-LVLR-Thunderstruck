"""LC200 rev. A schematic: calculations (HW-002) and netlist rules (CLAUDE.md, ADR-0002, TS-ISO-02)."""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from thunderstruck import lc200_rev_a as L
from thunderstruck.protection import TripChain

KICAD = Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad"
sys.path.insert(0, str(KICAD / "tools"))
D = importlib.import_module("lc200_design")


def _value(ref: str) -> float:
    v = next(p for p in D.PARTS if p.ref == ref).value.rstrip("ΩF")
    mult = {"k": 1e3, "M": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}
    return float(v[:-1]) * mult[v[-1]] if v[-1] in mult else float(v)


# --------------------------------------------------------------------------- calculations
def test_trip_window_is_symmetric_and_within_ina_swing():  # TS-PROT-01, TS-PWR-01
    i_pos, i_neg = L.trip_currents()
    assert i_pos == pytest.approx(51.4, abs=0.1)
    assert i_neg == pytest.approx(-i_pos)
    hi, lo = L.trip_voltages()
    assert hi <= 3.3 - 0.1
    assert lo >= 0.1


def test_trip_window_is_ratiometric_with_vref():  # thresholds and VREF come from the same 3V3A
    low_rail = L.RevA(v_rail=3.2)
    assert L.trip_currents(low_rail)[0] == pytest.approx(L.trip_currents()[0] * 3.2 / 3.3)


def test_uvlo_sits_between_rds_spec_and_lowest_rail():  # TS-PROT-12, TS-ISO-04
    rising, falling = L.uvlo_thresholds()
    assert rising == pytest.approx(7.93, abs=0.01)
    assert falling == pytest.approx(7.60, abs=0.01)
    assert falling > L.REV_A.v_gs_rds_spec
    assert rising < L.iso_rail_min() == pytest.approx(10.08, abs=0.01)


def test_internal_driver_uvlo_alone_would_be_too_low():  # reason for the external UVLO (TS-PROT-12)
    ucc27511_uvlo_max = 4.65  # V_ON max, datasheet SLUSAW9F
    assert ucc27511_uvlo_max < L.REV_A.v_gs_rds_spec


def test_node_dividers_cover_plus_minus_30_v():  # TS-DIAG-02
    assert L.divider_pin(30) == pytest.approx(3.026, abs=0.001)
    assert L.divider_pin(-30) == pytest.approx(0.114, abs=0.001)
    assert L.divider_lsb() == pytest.approx(16.6e-3, abs=0.1e-3)


def test_divider_current_into_unpowered_rail_is_microamps():  # TS-MEAS-07 back-powering
    i_backfeed = (42.1 - 3.3) / L.REV_A.r_div_top  # TVS clamp level at the datasheet point
    assert i_backfeed < 40e-6


def test_heartbeat_loss_switches_off_within_milliseconds():  # TS-PROT-07
    assert L.heartbeat_timeout(2.0) == pytest.approx(1.9e-3, abs=0.1e-3)
    assert L.heartbeat_timeout(3.0) == pytest.approx(6.0e-3, abs=0.1e-3)


def test_gate_turnoff_is_faster_than_the_trip_chain_assumption():  # TS-PROT-02, TS-PROT-06
    assert L.gate_off_time() == pytest.approx(0.157e-6, abs=0.005e-6)
    assert L.gate_off_time() < TripChain().gate_discharge
    assert L.gate_on_miller_time() == pytest.approx(1.01e-6, abs=0.01e-6)  # slow on, fast off
    assert L.gate_on_miller_time() > 5 * L.gate_off_time()


def test_minimum_load_of_the_unregulated_converter():  # TS-ISO-04
    assert L.bleed_current(12.0) == pytest.approx(8.9e-3, abs=0.05e-3)
    assert L.bleed_current(12.0) >= L.REV_A.min_load_frac * L.REV_A.i_iso_max
    # at the lowest rail the bleed alone is short; the LDO load has to make up ~1 mA (VERIFY, O-03)
    assert L.bleed_current(L.iso_rail_min()) == pytest.approx(7.46e-3, abs=0.05e-3)
    assert 12.0**2 / 2.7e3 < 0.125 * 0.5  # each 0805 below half its rating at nominal


def test_primary_ldo_dissipation_rev_a_4x100():  # HW-002 §5, CA-35 in the schematic
    p_ldo, p_res = L.primary_ldo_dissipation(L.REV_A.i_tx)
    assert L.REV_A.n_drop == 4 and L.REV_A.r_drop == 400.0
    assert p_ldo == pytest.approx(0.188, abs=0.002)
    assert p_res == pytest.approx(0.16, abs=0.01)
    assert p_res < 0.25  # 1206 rating
    old = L.RevA(r_drop=200.0, n_drop=2)  # rev. A before CA-35
    assert L.primary_ldo_dissipation(old.i_tx, old)[0] == pytest.approx(0.51, abs=0.01)
    assert L.primary_ldo_dissipation(5e-3, old)[0] == pytest.approx(0.099, abs=0.002)


def test_primary_ldo_chain_in_schematic_matches_model():  # CA-35
    chain = [p for p in D.PARTS if p.ref in ("R403", "R404", "R405", "R406")]
    assert len(chain) == L.REV_A.n_drop and all(p.value == "100Ω" and "1206" in p.footprint for p in chain)
    assert D.nets()["LDOP_IN"] == [("R406", "2"), ("C407", "1"), ("U402", "1")]


def test_ca40_transient_reservations_are_dnp_and_unspecified():
    for ref in ("D302", "D303", "D402"):
        p = next(p for p in D.PARTS if p.ref == ref)
        assert p.dnp and p.status == "OPEN" and p.lcsc == ""  # footprint only, no invented part


# --------------------------------------------------------------------------- design file consistency
@pytest.mark.parametrize(
    ("ref", "field"),
    [
        ("R501", "r_th_top"),
        ("R502", "r_th_mid"),
        ("R503", "r_th_bot"),
        ("R507", "r_uv_top"),
        ("R508", "r_uv_bot"),
        ("R509", "r_uv_hys"),
        ("R505", "r_uv_pullup"),
        ("R210", "r_div_top"),
        ("R211", "r_div_bot"),
        ("R510", "r_hb"),
        ("C506", "c_hb"),
        ("R101", "r_on"),
        ("R102", "r_off"),
    ],
)
def test_calculation_values_match_the_schematic(ref, field):
    assert _value(ref) == pytest.approx(getattr(L.REV_A, field))


def test_bleed_resistors_match_the_schematic():
    assert 1 / (1 / _value("R401") + 1 / _value("R402")) == pytest.approx(L.REV_A.r_bleed)


# --------------------------------------------------------------------------- netlist rules
def test_no_generic_ground_net():  # CLAUDE.md, ADR-0002
    forbidden = {"GND", "AGND", "DGND", "GNDA", "GNDD", "0V", "VSS", "COM"}
    assert not forbidden & set(D.nets())
    grounds = {n for n in D.nets() if "GND" in n or n.startswith("SHUNT_K")}
    assert grounds <= D.GROUND_NETS


def test_only_isolator_and_dcdc_cross_the_barrier():  # TS-ISO-02, ADR-0003
    crossing = set()
    for p in D.PARTS:
        nets = {n for n in p.pins.values() if n}
        if nets & D.SYS_NETS and nets - D.SYS_NETS:
            crossing.add(p.ref)
    assert crossing == D.BARRIER_PARTS


def test_isolator_sides_are_split_correctly():
    iso = next(p for p in D.PARTS if p.ref == "U301")
    side_a = {iso.pins[str(n)] for n in range(1, 9)}
    side_b = {iso.pins[str(n)] for n in range(9, 17)}
    assert side_a <= D.SYS_NETS
    assert not side_b & D.SYS_NETS


def test_every_net_has_two_connections():
    single = {n: v for n, v in D.nets().items() if len(v) < 2}
    assert single == {}


def test_bom_parts_have_lcsc_or_are_marked_open():  # CLAUDE.md: no invented part numbers
    for p in D.PARTS:
        if p.symbol in ("TestPoint", "NetTie_2", "Jumper", "Conn5", "Wire"):  # Wire: solder pad, no part
            continue
        assert p.lcsc or p.status == "OPEN", p.ref
        if p.status == "OPEN":
            assert p.note, p.ref


def test_gate_is_default_off():  # TS-SYS-04, TS-PROT-09
    nets = D.nets()
    assert ("R103", "1") in nets["GATE"] and ("R103", "2") in nets["ISO_GND"]  # gate pull-down
    assert ("R512", "2") in nets["ISO_DGND"]  # GATE_CMD pull-down during MCU reset
    assert ("U101", "5") in nets["FAULT"]  # latch output drives the inverting driver input
    and3 = next(p for p in D.PARTS if p.ref == "U503")
    assert {and3.pins["1"], and3.pins["3"], and3.pins["6"]} == {"HB_OK", "UVLO_OK", "GATE_CMD"}


def test_fault_latch_cannot_be_cleared_by_a_clock_glitch():  # ADR-0004 #1
    latch = next(p for p in D.PARTS if p.ref == "U502")
    assert latch.pins["2"] == "3V3_ISO"  # D = 1: any clock edge sets the fault
    assert latch.pins["7"] == "OC_N"  # comparators set
    assert latch.pins["6"] == "FAULT_CLR_N"  # only the MCU clears


def test_every_sheet_is_populated():  # separately reviewable sections
    assert {p.sheet for p in D.PARTS} == set(D.SHEETS)


@pytest.mark.skipif(shutil.which("kicad-cli") is None, reason="kicad-cli not installed")
def test_committed_schematic_matches_design(tmp_path):
    net = tmp_path / "lc200.net"
    subprocess.run(
        [
            "kicad-cli",
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadsexpr",
            "-o",
            str(net),
            str(KICAD / "lc200.kicad_sch"),
        ],
        check=True,
        capture_output=True,
    )
    spec = importlib.util.spec_from_file_location("check_netlist", KICAD / "tools" / "check_netlist.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.diff(net) == []


# ------------------------------------------------------------ HDA-002 dispositions (docs/reviews/HDA-002.md)
def test_trip_window_tolerance_corners():  # HDA2-05 / CA-37
    lo_pos, hi_pos, lo_neg, hi_neg = L.trip_current_bounds()
    assert lo_pos == pytest.approx(48.98, abs=0.02)
    assert hi_pos == pytest.approx(53.83, abs=0.02)
    assert (lo_neg, hi_neg) == pytest.approx((-hi_pos, -lo_pos), abs=0.02)
    assert lo_pos < L.trip_currents()[0] < hi_pos


def test_lowest_trip_corner_clears_the_largest_normal_cell_peak():  # no nuisance trip at 16 V RMS, -5 % resistors
    from thunderstruck.branch_currents import V_PEAK_MAX, max_cell_current_bound

    assert L.trip_current_bounds()[0] > max_cell_current_bound(V_PEAK_MAX) + 9.0


def test_survivability_uses_the_highest_trip_corner():  # HDA2-05: peak from 53.8 A, not 51.4 A
    from thunderstruck.params import WORST_CASE_FAULT
    from thunderstruck.protection import peak_current

    hi = L.trip_current_bounds()[1]
    assert peak_current(hi, fc=WORST_CASE_FAULT, cold=True) > peak_current(51.4, fc=WORST_CASE_FAULT, cold=True)
    assert peak_current(hi, fc=WORST_CASE_FAULT, cold=True) == pytest.approx(225, abs=1)


def test_node_divider_overdrive_is_current_limited_within_tlv9064_rating():  # HDA2-02 disposition
    # SBOS839N abs. max: inputs beyond the rails +-0.5 V are allowed when current-limited to <= 10 mA (footnote 2)
    assert L.divider_pin(46.0) > 3.3 + 0.5  # the clamp diodes do conduct at +46 V ...
    i_80 = (80.0 - (3.3 + 0.5)) / L.REV_A.r_div_top
    assert i_80 < 100e-6  # ... but 1 MOhm limits it to ~76 uA, two decades below 10 mA
    assert i_80 < 10e-3 / 100


def test_primary_ldo_thermal_rise_with_datasheet_theta_ja():  # HDA2-03 confirmed (SBVS186H)
    old = L.RevA(r_drop=200.0, n_drop=2)
    p_ldo, _ = L.primary_ldo_dissipation(old.i_tx, old)
    assert p_ldo * old.theta_ja_ldo == pytest.approx(108, abs=1)  # K rise at continuous TX: not acceptable
    four = L.RevA(r_drop=400.0, n_drop=4)  # CA-35, now the rev. A baseline
    p4, p_each = L.primary_ldo_dissipation(four.i_tx, four)
    assert p4 == pytest.approx(0.188, abs=0.001)
    assert p4 * four.theta_ja_ldo == pytest.approx(40, abs=1)
    assert p_each == pytest.approx(0.16, abs=0.001)
    assert four.v_aux - four.i_tx * four.r_drop - 3.3 > 0  # still in regulation at 40 mA (dropout VERIFY)


def test_primary_ldo_worst_case_is_below_the_tx_current():  # RA-001 R4 (independent review 13-12-2026)
    i, p = L.primary_ldo_worst_case()
    assert i == pytest.approx(25.9e-3, abs=0.1e-3)  # inside the idle..TX range, so it really occurs
    assert p == pytest.approx(0.268, abs=0.002)
    assert p > L.primary_ldo_dissipation(L.REV_A.i_tx)[0]  # 0.188 W at i_tx was not the worst case
    assert p * L.REV_A.theta_ja_ldo == pytest.approx(56.8, abs=0.3)  # K, not the 40 K in HW-002 §3 #12
    hi = L.RevA(v_aux=24.0 * 1.1)
    assert L.primary_ldo_worst_case(hi)[1] * hi.theta_ja_ldo == pytest.approx(70.8, abs=0.3)
    i_short = L.REV_A.v_aux / L.REV_A.r_drop  # LDO output shorted: chain alone limits the current
    assert i_short**2 * L.REV_A.r_drop / L.REV_A.n_drop == pytest.approx(0.36)  # W per 1206 resistor (0.25 W)


def test_aux_feed_stays_inside_the_ps401_input_range():  # RA-001 R21 (ChatGPT audit 13-12-2026, datasheet checked)
    from thunderstruck import params as P

    v = P.AUX_SELECTED.v_feed
    assert v * (1 + P.AUX_FEED_TOL) <= P.PS401_VIN_MAX + 1e-9  # 26.4 V
    assert P.AUX_SELECTED.v_min_module >= P.PS401_VIN_MIN  # 21.6 V at the far end of the daisy chain
    assert P.PS401_VIN_MAX < 28.8  # a 24 V lead-acid charger (2 x 14.4 V) is outside the converter range
    assert P.PS401_VIN_SURGE == 30.0  # D402 cannot clamp a 26.4 V-standoff surge below 30 V: requirement on the feed
