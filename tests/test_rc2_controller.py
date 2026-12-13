"""RC2 step 1b, controller board (HW-010 §2a, §6): RA-001 R4/R6/R8 and the SATA system bus.

Datasheets checked 13-12-2026 (JLCPCB/LCSC copies): SP3485 (differential threshold -0.2..+0.2 V, RO high-Z while
RE = 1), CA-IS3742 (V_IH 2.0 V), UNI-ROYAL 2512 thick film (1 W at 70 °C, derated above).
"""

import importlib
import sys
from pathlib import Path

import pytest

from thunderstruck import lc200_rev_a as L
from thunderstruck import modules as MOD
from thunderstruck import params as P

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware" / "lc200" / "kicad" / "tools"))
R = importlib.import_module("lc200_rc2")
_, CTRL = R.boards()
PART = {p.ref: p for p in CTRL.PARTS}

SP3485_VTH = 0.2  # V, VERIFY checked: differential input threshold
CA_IS3742_VIH = 2.0  # V, VERIFY checked: input logic high
R2512_P70 = 1.0  # W, VERIFY checked: UNI-ROYAL 2512 rating at 70 °C
V_3V3 = 3.3
R_TERM_BOTH_ENDS = 120 / 2


def _ohm(ref):
    v = PART[ref].value.rstrip("Ω")
    return float(v[:-1]) * 1e3 if v.endswith("k") else float(v)


def test_sata_bus_replaces_the_daisy_headers():
    assert "J301" not in PART and "J302" not in PART
    pins = PART["J303"].pins
    assert [pins[f"P{i}"] for i in (1, 4, 7, 10, 13)] == ["RS485_A", "RS485_B", "AUX24", "SYS_GND", "HEARTBEAT"]
    assert all(pins[f"P{i}"] == pins[f"P{3 * ((i - 1) // 3) + 1}"] for i in range(1, 16))  # groups of three
    assert not {"SYNC", "RSV1", "RSV2"} & set(CTRL.nets())  # dropped with the IDC daisy (ADR-0003 A + C)


def test_heartbeat_is_the_outer_wire_next_to_ground_only():
    order = R.SATA_GROUPS
    assert order.index("HEARTBEAT") == len(order) - 1 and order[-2] == "SYS_GND"


def test_rs485_failsafe_meets_the_receiver_threshold():  # RA-001 R6
    def idle(r):
        return V_3V3 * R_TERM_BOTH_ENDS / (2 * r + R_TERM_BOTH_ENDS)

    rc1 = idle(680)
    assert rc1 == pytest.approx(0.139, abs=1e-3) and rc1 < SP3485_VTH  # RC1: undefined idle bus
    v = idle(_ohm("R303"))
    assert _ohm("R303") == _ohm("R304") == 390
    assert v == pytest.approx(0.236, abs=1e-3) and v > SP3485_VTH


def test_rx_has_a_pull_up_while_transmitting():  # RA-001 R8: RE and DE tied, RO high-Z while sending
    assert PART["U302"].pins["2"] == PART["U302"].pins["3"] == "DE_SYS"
    assert set(PART["R307"].pins.values()) == {"RX_SYS", "3V3_SYS"}


def test_heartbeat_pull_down_keeps_a_valid_high():  # HW-010 §2a
    r305, r306 = _ohm("R305"), _ohm("R306")
    assert r306 == 10e3 and PART["C304"].dnp
    v_high = V_3V3 * r306 / (r305 + r306)
    assert v_high == pytest.approx(3.0, abs=0.01) and v_high > CA_IS3742_VIH
    i_source = V_3V3 / ((r305 + r306) / MOD.N_LC200_OPERATIONAL)
    assert i_source == pytest.approx(3.0e-3, abs=0.01e-3)  # 10 modules on one heartbeat source


def test_primary_series_resistors_survive_a_shorted_ldo():  # RA-001 R4
    chain = [PART[r] for r in ("R403", "R404", "R405", "R406")]
    assert all(p.footprint.endswith("R_2512_6332Metric") and p.lcsc == "C35218" for p in chain)
    r_total = sum(_ohm(p.ref) for p in chain)
    assert r_total == L.REV_A.r_drop  # same 400 Ohm: LDO and AUX budget calculations unchanged
    v_max = P.AUX_SELECTED.v_feed * (1 + P.AUX_FEED_TOL)
    p_each = (v_max / r_total) ** 2 * r_total / len(chain)
    assert p_each == pytest.approx(0.436, abs=1e-3)
    assert p_each <= R2512_P70 / 2  # at most half the 70 °C rating


# STM32C031 LQFP32 pin -> ADC channel, DS13867 Rev 3 Table 12 (checked 13-12-2026)
STM32C031_LQFP32_ADC = {"7": 0, "8": 1, "9": 2, "10": 3, "11": 4, "12": 5, "13": 6, "14": 7, "15": 17, "16": 18}
STM32C031_LQFP32_ADC |= {"17": 19, "22": 11}  # PB2, PA11 (reserve, HW-008)


def test_every_analog_net_lands_on_an_adc_pin():  # RA-001 R19
    u601 = PART["U601"].pins
    analog = {pin for pin, net in u601.items() if net and (net.endswith("_ADC") or net == "VREF_MCU")}
    assert analog == {"7", "8", "9", "10", "11", "12", "13", "15", "16"}
    assert analog <= set(STM32C031_LQFP32_ADC)
    assert (u601["15"], u601["16"]) == ("VREF_MCU", "VDSF_ADC")  # PB0 = ADC_IN17, PB1 = ADC_IN18
    assert {u601["17"], u601["22"]} == {"IO_PB2", "IO_PA11"}  # analog-capable reserve pins on J603
