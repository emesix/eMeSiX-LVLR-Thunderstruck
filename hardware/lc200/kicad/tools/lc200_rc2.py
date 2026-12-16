"""LC200 rev. A RC2 (ADR-0015 variant B, HW-010): the RC1 netlist split into a power board and a controller board.

    python3 hardware/lc200/kicad/tools/generate.py --rc2

Step 1a of HW-010 §9: a pure split. Every RC1 part goes to exactly one board (stack_study.partition("B")), and the
nets that span both boards go through J701A/B (power) <-> J702A/B (controller), a 2x7 + 2x6 board-to-board pair
(HW-012). Step 1b applies the RA-001 corrections per board on top of the split (controller_rc2()).
"""

from dataclasses import replace
from pathlib import Path

import lc200_design as D
import stack_study

OUT = Path(__file__).resolve().parents[2] / "kicad-rc2"

# Board-to-board pinout (HW-012): logical pins 1..14 on the 2x7 pair J701A/J702A, 15..26 on the 2x6 pair
# J701B/J702B (pin n of B = logical 14 + n). Straight through, no cable: the two different column lengths and the
# standoffs fix the orientation. RA-002 m2: 3V3_ISO (12) is not next to GATE_CMD (5), not even diagonally; the
# lines it does neighbour reach the power board through the R3 series resistors.
STACK_PINOUT = {
    "1": "12V_ISO",
    "2": "ISO_DGND",
    "3": "ISO_DGND",
    "4": "ISO_DGND",
    "5": "GATE_CMD",
    "6": "FAULT_CLR_N",
    "7": "HB_ISO",
    "8": "ISO_DGND",
    "9": "FAULT",
    "10": "HB_OK",
    "11": "UVLO_OK",
    "12": "3V3_ISO",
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
STACK_SPLIT = {"A": range(1, 15), "B": range(15, 27)}  # logical pins per connector half

# RA-001 R3 / HW-008 rule 4: every line the MCU can touch enters the power board through a series element. The
# stack connector carries the MCU-side name, the power board keeps the RC1 name for its internal node.
R3_SERIES = {  # internal node: (series value, why)
    "FAULT": ("10k", "latch-Q naar MCU; een GPIO-output kan IN- niet meer overstemmen"),
    "UV_DIV": (
        "470k",
        "RA-002 E1: UVLO-deler (21 k); een MCU-output verschuift de UVLO hooguit 0,35 V; C605 voedt de ADC",
    ),
    "VREF": ("10k", "referentie; MCU leest alleen"),
    "HB_ISO": ("1k", "heartbeat in; 1 k i.p.v. 10 k: 5 RC <= halve periode bij 1 kHz (ladingspomp C505)"),
    "HB_OK": ("10k", "comparatoruitgang; MCU leest alleen"),
    "UVLO_OK": ("10k", "comparatoruitgang; MCU leest alleen"),
    "GATE_CMD": ("10k", "MCU-commando; open = R512 trekt laag (gate uit)"),
}
MCU_SIDE = {n: f"{n}_MCU" for n in (*R3_SERIES, "FAULT_CLR_N")}
STACK_PINOUT = {k: MCU_SIDE.get(v, v) for k, v in STACK_PINOUT.items()}

SYMBOLS = dict(D.SYMBOLS)
SYMBOLS["Schottky"] = ("D", [("1", "K", "passive", "L"), ("2", "A", "passive", "R")])
SYMBOLS["Conn2x4"] = ("J", [(str(i), str(i), "passive", "L" if i % 2 else "R") for i in range(1, 9)])
SYMBOLS["Reg3"] = ("U", [("1", "VIN", "passive", "L"), ("2", "GND", "passive", "L"), ("3", "VOUT", "passive", "R")])
SYMBOLS["Conn2x7"] = ("J", [(str(i), str(i), "passive", "L" if i % 2 else "R") for i in range(1, 15)])
SYMBOLS["Conn2x6"] = ("J", [(str(i), str(i), "passive", "L" if i % 2 else "R") for i in range(1, 13)])
SYMBOLS["ConnSATAPower"] = ("J", [(f"P{i}", f"P{i}", "passive", "L") for i in range(1, 16)])

# HW-010 §2a: SATA power splitter as the system bus. Each wire serves a group of three pins; HEARTBEAT is the outer
# wire, next to SYS_GND only.
SATA_GROUPS = ("RS485_A", "RS485_B", "AUX24", "SYS_GND", "HEARTBEAT")
SATA_PINOUT = {f"P{i}": SATA_GROUPS[(i - 1) // 3] for i in range(1, 16)}
TOWER_FP = "lc200:Tower_M6_Pad11"  # HW-013: J101/J102/J107 on brass towers (RC2 only; RC1 keeps the M6 pad)
SATA_FP = "lc200:SATA_Power_15P_Male_Horizontal"  # Hanbo SATA-019M-15PS1BY, THT (generate.py, HW-016 F-2)

STACK_FP = {  # PROVISIONAL generic footprints (HW-011 §5 gate): real Samtec land patterns before the order
    "power": {"A": "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical",
              "B": "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical"},
    "controller": {"A": "Connector_PinHeader_2.54mm:PinHeader_2x07_P2.54mm_Vertical",
                   "B": "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical"},  # hole pattern = J701x
}  # fmt: skip
STACK_MPN = {"power": "TSW-1{n:02d}-07-L-D", "controller": "CES-1{n:02d}-01-S-D"}  # HW-016 F-1 (Samtec F-226)
STACK_NOTE = {
    "power": "HW-016 F-1: pinheader, post 5,84 (TSW lead style -07), steekt in de CES-socket onder de controller",
    "controller": "HW-016 F-1: low-profile socket 5,08 mm, gemonteerd aan de ONDERZIJDE, gesoldeerd op de bovenzijde. "
    "Footprint = het gatenpatroon van J701x; de socket is een doorverbinding, pin n ligt boven pin n van J701x",
}


def stack_connectors(board: str, sheet: str = "stack") -> list[D.Part]:
    base = "J701" if board == "power" else "J702"
    out = []
    for half, logical in STACK_SPLIT.items():
        pins = {str(i + 1): STACK_PINOUT[str(n)] for i, n in enumerate(logical)}
        sym = f"Conn2x{len(pins) // 2}"
        mpn = STACK_MPN[board].format(n=len(pins) // 2)
        out.append(D.Part(base + half, sym, "STACK_" + half, STACK_FP[board][half], pins, sheet, "", mpn, "OPEN",
                          note=STACK_NOTE[board], extra={"assembly": "hand"}))  # fmt: skip
    return out


def _passive(ref: str, size: str, value: str, a: str, b: str, sheet: str, note: str = "") -> D.Part:
    lcsc, mpn = D._CAT[size][value]
    unit = "Ω" if size.startswith("R") else "F"
    return D.Part(ref, size[0], f"{value}{unit}", D.FP[size], {"1": a, "2": b}, sheet, lcsc, mpn, "LISTING", note=note)


def _zero(ref: str, a: str, b: str, sheet: str, note: str) -> D.Part:
    return D.Part(
        ref, "R", "0Ω", D.FP["R0603"], {"1": a, "2": b}, sheet, "C21189", "0603WAF0000T5E", "LISTING", note=note
    )


def _tp(ref: str, net: str, sheet: str, note: str = "no BOM") -> D.Part:
    return D.Part(ref, "TestPoint", net, "TestPoint:TestPoint_Pad_D1.0mm", {"1": net}, sheet, status="DS", note=note)


def _dnp(ref: str, symbol: str, fp: str, a: str, b: str, sheet: str, note: str, value: str = "OPEN") -> D.Part:
    return D.Part(ref, symbol, value, fp, {"1": a, "2": b}, sheet, status="OPEN", dnp=True, note=note)


def _renamed(p: D.Part, mapping: dict) -> D.Part:
    return replace(p, pins={k: mapping.get(v, v) for k, v in p.pins.items()})


INJECT = "injectiepunt: alleen zwevende labvoeding, module zonder celvermogen (HW-008 regel 6)"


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
            lcsc="C56202643",
            mpn="SATA-019M-15PS1BY",
            status="LISTING",
            note="SATA-voedingsconnector, apparaatzijde (male), haaks, THT, handgesoldeerd. Hanbo, footprint volgens "
            "tekening rev A4 (HW-016 F-2). Label: 24 V - niet voor pc",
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
    return _controller_dfr(out + list(swap.values()))  # J303, C304, R307


def _controller_dfr(parts: list) -> list:
    """HW-008 on the controller: separation points, test pads, reserve I/O, options. Open = safe (rule 1)."""
    io = {"1": "IO_PB9", "2": "IO_PC14", "3": "IO_PC15", "17": "IO_PB2", "20": "IO_PC6", "22": "IO_PA11"}  # DS13867
    io["28"] = "HB_SENSE"  # RA-002 E2: PB4 listens to the heartbeat through R605, never drives VO2 directly
    out = []
    for p in parts:
        p = _renamed(p, MCU_SIDE)
        if p.ref == "U601":
            p = replace(p, pins={k: io.get(k, v) for k, v in p.pins.items()})
        elif p.ref == "U402":
            p = replace(p, pins={**p.pins, "5": "3V3_SYS_REG"})
        elif p.ref == "C408":
            p = replace(p, pins={"1": "3V3_SYS_REG", "2": "SYS_GND"}, note="C_out LDO, aan de regelaarzijde van R408")
        elif p.ref == "J601":
            p = replace(
                p, lcsc="C22438102", mpn="PZ1.27-1x5P ZZ", status="LISTING", dnp=False, extra={"assembly": "hand"},
                note="SWD bestukt (HW-008); alleen via USB-isolator of laptop op batterij (HW-010 §5)",
            )  # fmt: skip
        out.append(p)
    C, M, S = "communication", "mcu", "isolated_supply"
    out += [
        _zero("R408", "3V3_SYS_REG", "3V3_SYS", S, "HW-008: U402 los te testen; rail extern te voeden via TP402"),
        D.Part(
            "U403",
            "Reg3",
            "OPEN",
            "Converter_DCDC:Converter_DCDC_RECOM_R-78E-0.5_THT",
            {"1": "AUX24_MOD", "2": "SYS_GND", "3": "3V3_SYS_REG"},
            S,
            status="OPEN",
            dnp=True,
            note="DNP SIP-3 78xx-compatibele schakelregelaar 3,3 V (HW-008): bestukken en R403 uitnemen als de "
            "primaire LDO thermisch tegenvalt (RA-001 R4/R5)",
        ),  # fmt: skip
        _tp("TP410", "AUX24_MOD", S),
        _tp("TP411", "LDOP_IN", S),
        _tp("TP412", "SYS_GND", S, "scoopmassa SYS"),
        _tp("TP413", "3V3_ISO", M, INJECT + "; controller los testen zonder vermogensprint"),
        _tp("TP414", "12V_ISO", S),
        _tp("TP415", "ISO_DGND", M, "scoopmassa cel"),
        *(
            _tp(f"TP30{i + 1}", n, C)
            for i, n in enumerate(("TX_SYS", "RX_SYS", "DE_SYS", "TX_ISO", "RX_ISO", "DE_ISO"))
        ),
        D.Part(
            "J603",
            "Conn2x4",
            "IO_RESERVE",
            "Connector_PinHeader_1.27mm:PinHeader_2x04_P1.27mm_Vertical",
            {
                "1": "IO_PB9",
                "2": "IO_PC14",
                "3": "IO_PC15",
                "4": "IO_PB2",
                "5": "IO_PC6",
                "6": "IO_PA11",
                "7": "3V3_ISO",
                "8": "ISO_DGND",
            },
            M,
            status="OPEN",
            dnp=True,
            note="DNP reserve-I/O (HW-008): PB2 = ADC_IN19, PA11 = ADC_IN11 (DS13867 Rev 3)",
        ),  # fmt: skip
        D.Part(
            "TH601",
            "Thermistor",
            "10k B3380",
            D.FP["R0603"],
            {"1": "IO_PB2", "2": "ISO_DGND"},
            M,
            "C13564",
            "NCP18XH103F03RB",
            "LISTING",
            dnp=True,
            note="DNP print-NTC onder de MCU (HW-008, RA-001 R5) op PB2",
        ),  # fmt: skip
        _dnp("R603", "R", D.FP["R0603"], "3V3_ISO", "IO_PB2", M, "DNP deler print-NTC", "10kΩ"),
        _dnp("C604", "C", D.FP["C0603"], "IO_PB2", "ISO_DGND", M, "DNP filter print-NTC", "100nF"),
        _passive("R605", "R0603", "10k", "HB_ISO_MCU", "HB_SENSE", M, "RA-002 E2: PB4 kan VO2 niet overstemmen"),
        _passive(
            "C605",
            "C0603",
            "100n",
            "UV_DIV_MCU",
            "ISO_DGND",
            M,
            "RA-002 E1: ladingsbuffer voor de ADC achter R521 470 k (DS13867 R_AIN max 50 k, C_ADC 5 pF)",
        ),
    ]
    return out


def power_rc2(parts: list) -> list:
    """RC2 step 1b + HW-008, power board: RA-001 R3/R7/R9/R17/O-39 and the rework provisions. Open = safe."""
    drv = {"FAULT": "DRV_IN_N", "GATE_EN": "DRV_IN_P", "12V_ISO": "DRV_VDD"}
    out = []
    for p in parts:
        if p.ref == "U101":  # HW-008: 0 Ohm into IN-, IN+ and VDD; open = output low (SLUSAW9F pin table)
            p = replace(p, pins={k: drv.get(v, v) if k in ("1", "5", "6") else v for k, v in p.pins.items()})
        elif p.ref in ("C101", "C102"):
            p = _renamed(p, {"12V_ISO": "DRV_VDD"})
        elif p.ref == "U401":
            p = replace(p, pins={**p.pins, "5": "3V3_ISO_REG"})
        elif p.ref in ("J101", "J102"):  # HW-013: brass tower with a 4 mm socket (RC1 keeps the M6 pad)
            p = replace(p, footprint=TOWER_FP, note=p.note + "; HW-013: toren A/B, bus + toren VOORLOPIG (O-21)")
        elif p.ref == "C404":
            p = replace(p, pins={"1": "3V3_ISO_REG", "2": "ISO_DGND"}, note="C_out LDO, aan de regelaarzijde van R407")
        elif p.ref == "NT401":
            p = replace(
                p, pins={"1": "ISO_GND", "2": "ISO_DGND"},
                note="RA-001 R9: digitale retour (en die van PS401/driver) naar het sterpunt, niet door ISO_AGND",
            )  # fmt: skip
        out.append(p)
    P, ST, MS, PR, S = "power", "stack", "measurement", "protection", "isolated_supply"
    for node, (value, why) in R3_SERIES.items():
        ref = f"R5{20 + list(R3_SERIES).index(node)}"
        out.append(_passive(ref, "R0603", value, MCU_SIDE[node], node, ST, f"RA-001 R3: {why}"))
    out += [
        D.Part(
            "J107", "Banana", "RES_LO", TOWER_FP, {"1": "RES_LO"}, P, status="OPEN",
            note="HW-013: derde vermogensaansluiting (RES_LO) voor BYPASS; zelfde 4 mm-bus/M6 als J101/J102 (O-21). "
            "Brug J101-J102 = BYPASS; J102-J107 mag nooit overbrugbaar zijn (schakelaar kortgesloten)",
            extra={"assembly": "hand"},
        ),  # fmt: skip
        _zero("R527", "FAULT_CLR_N_MCU", "FAULT_CLR_N", PR, "RA-001 R7: /CLR direct (RC1-gedrag); open = R511 houdt"
              " /CLR hoog, latch blijft staan"),  # fmt: skip
        _dnp("C527", "C", D.FP["C0603"], "FAULT_CLR_N_MCU", "FAULT_CLR_N", PR,
             "DNP RA-001 R7: R527 uit + C527 in = alleen een flank wist de latch (geen auto-retry)"),  # fmt: skip
        _dnp("D502", "Schottky", "Diode_SMD:D_SOD-323", "POR_N", "OC_N", PR,
             "DNP RA-001 R17: power-on-preset, latch start in FAULT; alleen bestukken na meting van de tripvertraging"),
        _dnp("R529", "R", D.FP["R0603"], "3V3_ISO", "POR_N", PR, "DNP RA-001 R17", "100kΩ"),
        _passive("R530", "R0603", "10k", "VREF", "3V3A", MS,
                 "RA-001 R22: R206 open -> VREF naar 3V3A -> UV_DIV < VREF -> UVLO_OK laag -> gate uit"),
        _dnp("C509", "C", D.FP["C0603"], "POR_N", "ISO_DGND", PR, "DNP RA-001 R17: tau 0,1 s", "1uF"),
        _dnp("R104", "R", D.FP["R1206"], "RES_LO", "SNUB", P, "DNP O-39 snubber R (waarde na meting)"),
        _dnp("C103", "C", "Capacitor_SMD:C_1210_3225Metric", "SNUB", "PWR_B", P, "DNP O-39 snubber C"),
        _zero("R105", "FAULT", "DRV_IN_N", P, "HW-008: driver los te testen; open = IN- zwevend = OUT laag"),
        _zero("R106", "GATE_EN", "DRV_IN_P", P, "HW-008: open = IN+ zwevend = OUT laag; IN+ extern alleen zonder "
              "celvermogen"),  # fmt: skip
        _zero("R107", "12V_ISO", "DRV_VDD", P, "HW-008: driverstroom meetbaar; open = geen VDD = UVLO = OUT laag"),
        _zero("R407", "3V3_ISO_REG", "3V3_ISO", S, "HW-008: U401 los te testen; open = module uit (veilig)"),
        _tp("TP102", "DRV_IN_N", P),
        _tp("TP103", "DRV_IN_P", P),
        _tp("TP104", "GATE_H", P),
        _tp("TP105", "GATE_L", P),
        _tp("TP106", "ISO_DRV_GND", P, "scoopmassa driver"),
        _tp("TP203", "VDSF_SPARE", MS, "reservekanaal U203 (DNP)"),
        _tp("TP403", "3V3_ISO", S, INJECT),
        _tp("TP404", "3V3A", S),
        _tp("TP405", "ISO_AGND", S, "scoopmassa analoog"),
        _tp("TP406", "ISO_DGND", S, "scoopmassa digitaal; massa voor de labvoeding op TP401"),
        *(_tp(f"TP5{i:02d}", n, PR) for i, n in enumerate(
            ("TH_HI", "TH_LO", "UV_DIV", "UVLO_OK", "HB_OK", "GATE_EN", "GATE_CMD", "HB_ISO", "FAULT_CLR_N"), 4)),
    ]  # fmt: skip
    return out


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
        self.SYS_NETS = D.SYS_NETS | {"3V3_SYS_REG"}  # RC2: U402 output before R408 (HW-008)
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
        power_rc2(power) + stack_connectors("power"),
        "LC200 RC2 - vermogensprint (ADR-0015 variant B, HW-010).\\n"
        "Schakelaar, shunt, gate driver, meetketen en de volledige hardwarebeveiliging.\\n"
        "Een celdomein + CHASSIS, geen SYS. Veilig zonder controller: geen 12V_ISO -> UVLO.\\n"
        "J701A/B naar de controller (print-op-print, HW-012). Nog geen productieorder.",
    )
    ct = Board(
        "controller",
        "LC200 RC2 controllerprint",
        controller_rc2(ctrl) + stack_connectors("controller"),
        "LC200 RC2 - controllerprint (ADR-0015 variant B, HW-010).\\n"
        "SYS-domein (SATA-bus, RS-485, PS401) en celdomein (MCU, SWD) met de barriere.\\n"
        "Barriere SYS_GND <-> cel: alleen U301 en PS401. SWD alleen via USB-isolator.\\n"
        "J702A/B naar de vermogensprint (print-op-print, HW-012). Nog geen productieorder.",
    )
    return pw, ct


def projects():
    pw, ct = boards()
    return [(pw, OUT / "power", "lc200_power"), (ct, OUT / "controller", "lc200_ctrl")]
