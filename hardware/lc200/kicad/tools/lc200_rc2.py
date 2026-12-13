"""LC200 rev. A RC2 (ADR-0015 variant B, HW-010): the RC1 netlist split into a power board and a controller board.

    python3 hardware/lc200/kicad/tools/generate.py --rc2

Step 1a of HW-010 §9: a pure split. Every RC1 part goes to exactly one board (stack_study.partition("B")), and the
nets that span both boards go through J701 (power) <-> J702 (controller), a keyed 2x13 box header pair with a
ribbon cable. Step 1b applies the RA-001 corrections per board on top of the split (controller_rc2()).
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
SYMBOLS["ConnSATAPower"] = ("J", [(f"P{i}", f"P{i}", "passive", "L") for i in range(1, 16)])

# HW-010 §2a: SATA power splitter as the system bus. Each wire serves a group of three pins; HEARTBEAT is the outer
# wire, next to SYS_GND only.
SATA_GROUPS = ("RS485_A", "RS485_B", "AUX24", "SYS_GND", "HEARTBEAT")
SATA_PINOUT = {f"P{i}": SATA_GROUPS[(i - 1) // 3] for i in range(1, 16)}
SATA_FP = "Connector_SATA_SAS:SATA_Amphenol_10029364-001LF_Horizontal"  # placeholder, VERIFY: bought part drawing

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


def _passive(ref: str, size: str, value: str, a: str, b: str, sheet: str, note: str = "") -> D.Part:
    lcsc, mpn = D._CAT[size][value]
    unit = "Ω" if size.startswith("R") else "F"
    return D.Part(ref, size[0], f"{value}{unit}", D.FP[size], {"1": a, "2": b}, sheet, lcsc, mpn, "LISTING", note=note)


def controller_rc2(parts: list) -> list:
    """RC2 step 1b, controller: RA-001 R4/R6/R8 and the SATA system bus (HW-010 §2a, §6). Datasheets 13-12-2026."""
    by = {p.ref: p for p in parts}
    S = "communication"
    new = [
        D.Part(
            "J303",
            "ConnSATAPower",
            "SATA_PWR",
            SATA_FP,
            dict(SATA_PINOUT),
            S,
            status="OPEN",
            note="SATA-voedingsconnector, apparaatzijde (male), haaks, handgesoldeerd. Onderdeel en footprint "
            "VERIFY op de tekening van het gekochte onderdeel (HW-010 §2a). Label: 24 V - niet voor pc",
            extra={"assembly": "hand"},
        ),  # fmt: skip
        _passive("R303", "R0603", "390", "BIAS_P", "RS485_A", S, "RA-001 R6: 236 mV failsafe, terminatie 2 x 120"),
        _passive("R304", "R0603", "390", "RS485_B", "BIAS_N", S),
        _passive("R306", "R0603", "10k", "HB_SYS", "SYS_GND", S, "HW-010 §2a: 10 k, gebroken ader zweeft niet"),
        D.Part(
            "C304",
            "C",
            "OPEN",
            D.FP["C0603"],
            {"1": "HB_SYS", "2": "SYS_GND"},
            S,
            status="OPEN",
            dnp=True,
            note="DNP RC-filter over R306, waarde na de meting (HW-010 §2a)",
        ),
        _passive("R307", "R0603", "10k", "RX_SYS", "3V3_SYS", S, "RA-001 R8: RO is hoogohmig tijdens zenden"),
    ]
    chain = ("AUX24_MOD", "LDOP_IN1", "LDOP_IN2", "LDOP_IN3", "LDOP_IN")
    for k, ref in enumerate(("R403", "R404", "R405", "R406")):
        note = "RA-001 R4: kortsluiting LDO-uitgang 0,44 W per stuk, 2512 = 1 W" if k == 0 else ""
        new.append(_passive(ref, "R2512", "100", chain[k], chain[k + 1], by[ref].sheet, note))
    swap = {p.ref: p for p in new}
    out = [swap.pop(p.ref, p) for p in parts if p.ref not in {"J301", "J302"}]  # same place, new values
    return out + list(swap.values())  # J303, C304, R307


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
        controller_rc2(ctrl) + [replace(_stack_connector("J702", "stack"))],
        "LC200 RC2 - controllerprint (ADR-0015 variant B, HW-010).\\n"
        "SYS-domein (SATA-bus, RS-485, PS401) en celdomein (MCU, SWD) met de barriere.\\n"
        "Barriere SYS_GND <-> cel: alleen U301 en PS401. SWD alleen via USB-isolator.\\n"
        "J702 naar de vermogensprint (flatcable 2x13). Nog geen productieorder.",
    )
    return pw, ct


def projects():
    pw, ct = boards()
    return [(pw, OUT / "power", "lc200_power"), (ct, OUT / "controller", "lc200_ctrl")]
