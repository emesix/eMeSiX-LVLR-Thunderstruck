"""LC200 rev. A RC2 (ADR-0015 variant B, HW-010): the RC1 netlist split into a power board and a controller board.

    python3 hardware/lc200/kicad/tools/generate.py --rc2

Step 1 of HW-010 §9: a pure split. Every RC1 part goes to exactly one board (stack_study.partition("B")), and the
nets that span both boards go through J701 (power) <-> J702 (controller), a keyed 2x13 box header pair with a
ribbon cable. The RA-001 corrections and the HW-008 rework parts follow as separate, reviewable steps.
"""

from dataclasses import replace
from pathlib import Path

import lc200_design as D
import stack_study

OUT = Path(__file__).resolve().parents[2] / "kicad-rc2"

# Ribbon pinout, pin n on J701 = pin n on J702 (straight cable). A plug crimped the wrong way round maps n -> 27 - n:
# 12V_ISO (1) then lands on pin 26, which is not connected on either board, so the power board gets no 12V_ISO and
# the gate driver stays in UVLO. Ground pins between the signal groups; the ground at 2 mirrors onto the one at 25.
STACK_PINOUT = {
    "1": "12V_ISO",
    "2": "ISO_DGND",
    "3": "ISO_DGND",
    "4": "3V3_ISO",
    "5": "GATE_CMD",
    "6": "FAULT_CLR_N",
    "7": "HB_ISO",
    "8": "ISO_DGND",
    "9": "FAULT",
    "10": "HB_OK",
    "11": "UVLO_OK",
    "12": "ISO_DGND",
    "13": "I_ADC",
    "14": "VREF",
    "15": "UV_DIV",
    "16": "ISO_DGND",
    "17": "V_A_ADC",
    "18": "V_DA_ADC",
    "19": "V_B_ADC",
    "20": "ISO_DGND",
    "21": "VDSF_ADC",
    "22": "NTC1_ADC",
    "23": "NTC2_ADC",
    "24": "NTC3_ADC",
    "25": "ISO_DGND",
    "26": None,
}

SYMBOLS = dict(D.SYMBOLS)
SYMBOLS["Conn2x13"] = ("J", [(str(i), str(i), "passive", "L" if i % 2 else "R") for i in range(1, 27)])

STACK_FP = "Connector_IDC:IDC-Header_2x13_P2.54mm_Vertical"
STACK_NOTE = (
    "Box header 2x13, gecodeerd; flatcable naar de andere print (HW-010 §2). Kandidaat C19193812 XDFH-0254-2*13P: "
    "afmetingen en codering VERIFY in de datasheet. Pin 26 vrij: spiegelpositie van 12V_ISO"
)


def _stack_connector(ref: str, sheet: str) -> D.Part:
    return D.Part(
        ref, "Conn2x13", "STACK", STACK_FP, dict(STACK_PINOUT), sheet, "C19193812", "XDFH-0254-2*13P", "LISTING",
        note=STACK_NOTE, extra={"assembly": "hand"},
    )  # fmt: skip


class Board:
    """One RC2 board, with the lc200_design interface that generate.py uses."""

    Part = D.Part

    def __init__(self, name: str, title: str, parts: list, notes: str):
        self.name = name
        self.TITLE = title
        self.NOTES = notes
        self.PARTS = parts
        self.SYMBOLS = SYMBOLS
        used = {p.sheet for p in parts}
        self.SHEETS = {k: v for k, v in {**D.SHEETS, "stack": "Printverbinding"}.items() if k in used}
        self.SYS_NETS = D.SYS_NETS
        self.BARRIER_PARTS = D.BARRIER_PARTS & {p.ref for p in parts}
        self.GROUND_NETS = D.GROUND_NETS

    def nets(self) -> dict[str, list[tuple[str, str]]]:
        out: dict[str, list[tuple[str, str]]] = {}
        for p in self.PARTS:
            for pin, net in p.pins.items():
                if net is not None:
                    out.setdefault(net, []).append((p.ref, pin))
        return out

    def net_sheets(self) -> dict[str, set[str]]:
        out: dict[str, set[str]] = {}
        for p in self.PARTS:
            for net in p.pins.values():
                if net is not None:
                    out.setdefault(net, set()).add(p.sheet)
        return out


def _split():
    part = stack_study.partition("B")
    power = [p for p in D.PARTS if part[p.ref] == stack_study.POWER]
    ctrl = [p for p in D.PARTS if part[p.ref] == stack_study.CTRL]
    return power, ctrl


def boards() -> tuple[Board, Board]:
    power, ctrl = _split()
    pw = Board(
        "power",
        "LC200 RC2 vermogensprint",
        power + [_stack_connector("J701", "stack")],
        "LC200 RC2 - vermogensprint (ADR-0015 variant B, HW-010).\\n"
        "Schakelaar, shunt, gate driver, meetketen en de volledige hardwarebeveiliging.\\n"
        "Een celdomein + CHASSIS, geen SYS. Veilig zonder controller: geen 12V_ISO -> UVLO.\\n"
        "J701 naar de controller (flatcable 2x13). Nog geen productieorder.",
    )
    ct = Board(
        "controller",
        "LC200 RC2 controllerprint",
        ctrl + [replace(_stack_connector("J702", "stack"))],
        "LC200 RC2 - controllerprint (ADR-0015 variant B, HW-010).\\n"
        "SYS-domein (daisy, RS-485, PS401) en celdomein (MCU, SWD) met de barriere.\\n"
        "Barriere SYS_GND <-> cel: alleen U301 en PS401. SWD alleen via USB-isolator.\\n"
        "J702 naar de vermogensprint (flatcable 2x13). Nog geen productieorder.",
    )
    return pw, ct


def projects():
    pw, ct = boards()
    return [(pw, OUT / "power", "lc200_power"), (ct, OUT / "controller", "lc200_ctrl")]
