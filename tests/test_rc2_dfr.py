"""RC2 Design for Rework (HW-008, Vincent 13-12: hard design condition). Claims checked on the generated netlists.

UCC27511 (SLUSAW9F, pin functions): OUT is held low when IN+ or IN- is unbiased or floating -> a 0 Ohm in front of
IN+/IN- or VDD fails safe. The other separation points rely on the pull resistors named per row below.
"""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
D = importlib.import_module("lc200_design")
R = importlib.import_module("lc200_rc2")
POWER, CTRL = R.boards()
PW = {p.ref: p for p in POWER.PARTS}
CT = {p.ref: p for p in CTRL.PARTS}
RC1 = {p.ref: p for p in D.PARTS}
F_HB_MAX = 1e3  # REQ firmware: heartbeat at most 1 kHz (HW-010 §6, charge pump through R523)


def _on(board, net):
    return {r for r, _ in board.nets().get(net, [])}


# separation element -> (net that is left when it is removed, what makes that net safe)
OPEN_IS_SAFE = {
    "R105": ("DRV_IN_N", "U101 IN- floating -> OUT low"),
    "R106": ("DRV_IN_P", "U101 IN+ floating -> OUT low"),
    "R107": ("DRV_VDD", "no driver VDD -> UVLO -> OUT low"),
    "R407": ("3V3_ISO", "no 3V3_ISO: latch and AND unpowered, driver inputs float -> OUT low"),
    "R526": ("GATE_CMD", "R512 pulls GATE_CMD low -> GATE_EN low"),
    "R523": ("HB_ISO", "no edges into C505 -> HB_DC decays -> HB_OK low"),
    "R527": ("FAULT_CLR_N", "R511 holds /CLR high -> latch cannot be cleared"),
}


@pytest.mark.parametrize("ref", sorted(OPEN_IS_SAFE))
def test_removing_a_safety_path_element_leaves_a_safe_state(ref):  # HW-008 rule 1
    net, _ = OPEN_IS_SAFE[ref]
    assert net in PW[ref].pins.values()
    if ref == "R407":  # supply rail: the only source is U401 behind R407; the rest are loads and pull-ups
        assert PW["U401"].pins["5"] == "3V3_ISO_REG" and not any(r.startswith("U4") for r in _on(POWER, net))
        return
    feeders = {r for r in _on(POWER, net) if r != ref and r[:2] in ("R5", "R1", "R4") and r not in ("R511", "R512")}
    assert not feeders, f"{net} is also driven through {feeders}: removing {ref} would not isolate it"


def test_the_safe_pulls_are_in_place():
    assert set(PW["R512"].pins.values()) == {"GATE_CMD", "ISO_DGND"}  # pull-down
    assert set(PW["R511"].pins.values()) == {"3V3_ISO", "FAULT_CLR_N"}  # pull-up on the latch side of R527
    assert _on(POWER, "DRV_IN_N") == {"R105", "U101", "TP102"}
    assert _on(POWER, "DRV_IN_P") == {"R106", "U101", "TP103"}
    assert _on(POWER, "DRV_VDD") == {"R107", "U101", "C101", "C102"}
    assert _on(POWER, "HB_ISO") == {"R523", "C505", "TP511"}


def test_no_series_element_in_the_trip_path():  # HW-008 rule 1 (forbidden: OC_N, thresholds, I_FAST, VREF)
    for net in ("OC_N", "TH_HI", "TH_LO", "I_FAST", "VREF_DIV", "VREF_OUT"):
        new = _on(POWER, net) - set(RC1)
        assert new <= {"D502", "TP504", "TP505"}, (net, new)  # D502: DNP, parallel (POR), never in series
    assert PW["D502"].dnp and PW["R529"].dnp and PW["C509"].dnp  # R17 option, only after a trip-delay measurement
    assert _on(POWER, "VREF") - set(RC1) == {"R522", "R530"}  # 10 k branch to the MCU, R22 pull-up (parallel)
    assert PW["R206"] == RC1["R206"]  # no extra 0 Ohm in series


def test_open_r206_turns_the_gate_off():  # RA-001 R22, Vincent 14-12: simple fix
    assert set(PW["R530"].pins.values()) == {"VREF", "3V3A"} and PW["R530"].value == "10kΩ"
    vref, v3a, r_pull, r206 = 1.65, 3.3, 10e3, 47.0
    shift = (v3a - vref) / r_pull * r206  # R206 intact: the buffer carries the pull-up through 47 Ohm
    assert shift == pytest.approx(7.8e-3, abs=0.1e-3)
    assert shift / (50 * 0.5e-3) == pytest.approx(0.31, abs=0.01)  # INA gain 50, RS101 0.5 mOhm: 0.3 A of 51 A
    uv_div = {v: v * 27 / 127 for v in (12.0, 15.0)}  # nominal and the BZT52C15 clamp
    assert max(uv_div.values()) < v3a  # R206 open: VREF ~3V3A > UV_DIV -> UVLO_OK low -> GATE_EN low
    assert v3a - uv_div[12.0] == pytest.approx(0.75, abs=0.01)  # margin at nominal (INA REF load: VERIFY on board)


def test_nothing_on_the_kelvin_pair():  # HW-008 rule 2
    for net in ("SHUNT_KP", "SHUNT_KN", "INA_P", "INA_N"):
        assert _on(POWER, net) <= set(RC1), net


def test_every_mcu_line_enters_the_power_board_through_a_resistor():  # HW-008 rule 4, RA-001 R3
    supplies = {"12V_ISO", "3V3_ISO", "ISO_DGND"}
    for net in {n for n in R.STACK_PINOUT.values() if n} - supplies:
        parts = _on(POWER, net) - {"J701A", "J701B"}
        assert parts and not any(r.startswith("U") for r in parts), (net, parts)
        assert any(r.startswith("R") and PW[r].value != "0Ω" or r == "R527" for r in parts), (net, parts)
    assert {MCU for MCU in R.MCU_SIDE.values()} <= {n for n in R.STACK_PINOUT.values() if n}


def test_heartbeat_series_resistor_keeps_the_charge_pump_working():  # R523 1 k instead of 10 k
    r = 1e3
    c = 100e-9  # C505
    assert PW["R523"].value == "1kΩ" and PW["C505"].value == "100nF"
    assert 5 * r * c <= 1 / (2 * F_HB_MAX)  # settles within half a period at the fastest allowed heartbeat
    assert 5 * 10e3 * c > 1 / (2 * F_HB_MAX)  # 10 k (R3 default) would starve the pump


def _ohm(v):
    v = v.replace("Ω", "")
    return float(v[:-1]) * {"k": 1e3, "M": 1e6}[v[-1]] if v[-1] in "kM" else float(v)


def _uvlo_trip(mcu_volt, r_series):
    """12V_ISO where UV_DIV crosses VREF, MCU pin at mcu_volt through r_series (no 1M hysteresis)."""
    r_top, r_bot, vref = _ohm(PW["R507"].value), _ohm(PW["R508"].value), 3.3 / 2  # VREF = 3V3A / 2 (R204/R205)
    r_th = r_top * r_bot / (r_top + r_bot)
    v_th = r_th * (vref * (1 / r_th + 1 / r_series) - mcu_volt / r_series)  # Thevenin of the divider at the trip
    return v_th * (r_top + r_bot) / r_bot


def test_mcu_output_cannot_defeat_the_uvlo():  # RA-002 E1: firmware must not keep the gate on a collapsed rail
    r521 = _ohm(PW["R521"].value)
    assert r521 == 470e3
    nominal = 1.65 * (100 + 27) / 27
    assert nominal == pytest.approx(7.76, abs=0.01)
    assert _uvlo_trip(3.3, r521) == pytest.approx(7.41, abs=0.01)  # MCU high: trips 0.35 V later, still trips
    assert _uvlo_trip(0.0, r521) == pytest.approx(8.11, abs=0.01)  # MCU low: trips earlier (safe side)
    assert _uvlo_trip(3.3, 10e3) < 0  # the RC2 10 k never let the UVLO trip at all


def test_adc_reads_the_uvlo_divider_through_a_charge_reservoir():  # RA-002 E1, DS13867 Rev 4
    r_ain_max, c_adc, i_lkg = 50e3, 5e-12, 70e-9  # Table 55 (160.5 cycles), Table 54 (typ), Table 50 (typ)
    f_adc = 1e3  # ASSUME firmware samples this channel at most 1 kHz
    r, c = _ohm(PW["R521"].value), 100e-9
    assert CT["C605"].value == "100nF" and set(CT["C605"].pins.values()) == {"UV_DIV_MCU", "ISO_DGND"}
    assert r > r_ain_max  # direct sampling would violate R_AIN: the 100 nF reservoir supplies the sample charge
    assert c_adc / c < 1e-4  # charge sharing per conversion
    assert r * c_adc * f_adc < 0.005  # steady-state droop below 0.5 % at 1 kHz
    assert r * i_lkg / 1.65 < 0.025  # leakage error ~2 % (typical value only): fine for a supply monitor
    assert r * c == pytest.approx(0.047)  # 47 ms: slow, but 12V_ISO is a supply


def test_mcu_only_listens_to_the_heartbeat():  # RA-002 E2
    assert "U601" not in _on(CTRL, "HB_ISO_MCU")  # VO2 and the ribbon only
    assert _on(CTRL, "HB_SENSE") == {"U601", "R605"} and _ohm(CT["R605"].value) >= 10e3


def test_power_board_can_be_tested_alone_with_its_protection_active():
    """Floating lab supply on TP401/TP406 (12V_ISO), commands on TP510/TP511/TP512; the trip chain stays autonomous."""
    tps = {p.pins["1"] for r, p in PW.items() if r.startswith("TP")}
    assert {"12V_ISO", "ISO_DGND", "GATE_CMD", "HB_ISO", "FAULT_CLR_N", "FAULT", "OC_N", "GATE_EN"} <= tps
    assert {"TH_HI", "TH_LO", "UV_DIV", "UVLO_OK", "HB_OK", "GATE_H", "GATE_L", "3V3A", "ISO_AGND"} <= tps
    assert {"U501", "U502", "U503", "U101", "U401"} <= set(PW)  # trip, latch, AND, driver, own 3V3: all on board


def test_controller_can_be_tested_alone():
    tps = {p.pins["1"] for r, p in CT.items() if r.startswith("TP")}
    assert {"3V3_ISO", "ISO_DGND", "12V_ISO", "AUX24_MOD", "LDOP_IN", "3V3_SYS", "SYS_GND"} <= tps
    assert {"TX_SYS", "RX_SYS", "DE_SYS", "TX_ISO", "RX_ISO", "DE_ISO"} <= tps  # both sides of U301
    assert not CT["J601"].dnp and CT["J601"].lcsc  # SWD populated


def test_controller_options_and_reserve_io():
    assert CT["U403"].dnp and CT["U403"].pins == {"1": "AUX24_MOD", "2": "SYS_GND", "3": "3V3_SYS_REG"}
    assert set(CT["R408"].pins.values()) == {"3V3_SYS_REG", "3V3_SYS"}
    assert set(CT["C408"].pins.values()) == {"3V3_SYS_REG", "SYS_GND"}  # LDO output cap stays at the regulator
    j603 = set(CT["J603"].pins.values())
    assert {"IO_PB9", "IO_PC14", "IO_PC15", "IO_PB2", "IO_PC6", "IO_PA11", "3V3_ISO", "ISO_DGND"} == j603
    assert CT["TH601"].dnp and CT["TH601"].pins["1"] == "IO_PB2"


def test_gate_driver_return_goes_to_the_star_point():  # RA-001 R9
    assert set(PW["NT401"].pins.values()) == {"ISO_GND", "ISO_DGND"}
    ties = {r: set(p.pins.values()) for r, p in PW.items() if r.startswith("NT")}
    assert all("ISO_GND" in v for r, v in ties.items() if r in ("NT104", "NT201", "NT401"))  # tree, no loop


def test_test_pads_never_mix_domains():  # HW-008 rule 3 (position in the band is checked on the layout)
    for board in (POWER, CTRL):
        for p in board.PARTS:
            if p.ref.startswith("TP"):
                assert len(p.pins) == 1
    assert all(p.pins["1"] not in D.SYS_NETS for r, p in PW.items() if r.startswith("TP"))  # power board: no SYS
