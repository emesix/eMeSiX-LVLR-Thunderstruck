"""LC200 universal isolated AC/DC switch, rev. A: single source of truth for the netlist.

Schematic sheets, the preliminary PCB and the BOM are generated from this file (`generate.py`).
Every part carries a provenance status:

    DS      pinout/key values read in the manufacturer datasheet (source in docs/hardware/HW-002)
    LISTING only the JLCPCB/LCSC catalogue attributes were checked (passives, LEDs, connectors)
    OPEN    no part chosen yet; footprint is a placeholder (open issue named in `note`)

Ground nets follow ADR-0002. There is deliberately no net called GND.
"""

from dataclasses import dataclass, field

SHEETS = {
    "power": "Vermogenssectie",
    "measurement": "Meetketen",
    "protection": "Hardwarebeveiliging",
    "isolated_supply": "Geisoleerde voeding",
    "communication": "Communicatie",
    "mcu": "Controller",
}

# Domains for the barrier check (TS-ISO-02). Nets not listed belong to the floating cell domain.
SYS_NETS = {
    "SYS_GND",
    "AUX24",
    "AUX24_MOD",
    "LDOP_IN1",
    "LDOP_IN2",
    "LDOP_IN3",
    "LDOP_IN",
    "3V3_SYS",
    "RS485_A",
    "RS485_B",
    "HEARTBEAT",
    "SYNC",
    "RSV1",
    "RSV2",
    "HB_SYS",
    "RX_SYS",
    "TX_SYS",
    "DE_SYS",
    "TERM_A",
    "BIAS_P",
    "BIAS_N",
}
BARRIER_PARTS = {"U301", "PS401"}  # digital isolator and isolated DC/DC: the only parts touching both domains
GROUND_NETS = {"SYS_GND", "ISO_GND", "ISO_AGND", "ISO_DGND", "ISO_DRV_GND", "SHUNT_KP", "SHUNT_KN", "CHASSIS"}


@dataclass(frozen=True)
class Part:
    ref: str
    symbol: str  # symbol name in lc200.kicad_sym
    value: str
    footprint: str
    pins: dict  # pin number (str) -> net name, None = not connected
    sheet: str
    lcsc: str = ""
    mpn: str = ""
    status: str = "LISTING"
    dnp: bool = False
    note: str = ""
    extra: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- passive catalogue
# value -> (LCSC, MPN). All JLCPCB "basic" parts unless noted; checked against the JLCPCB parts API 12-12-2026.
R0603 = {
    "2.2": ("C22939", "0603WAF220KT5E"),
    "10": ("C22859", "0603WAF100JT5E"),
    "47": ("C23182", "0603WAF470JT5E"),
    "100": ("C22775", "0603WAF1000T5E"),
    "120": ("C22787", "0603WAF1200T5E"),
    "330": ("C23138", "0603WAF3300T5E"),
    "390": ("C23151", "0603WAF3900T5E"),  # RC2 RA-001 R6; JLCPCB API 13-12-2026
    "680": ("C23228", "0603WAF6800T5E"),
    "1k": ("C21190", "0603WAF1001T5E"),
    "4.7k": ("C23162", "0603WAF4701T5E"),
    "10k": ("C25804", "0603WAF1002T5E"),
    "27k": ("C22967", "0603WAF2702T5E"),
    "33k": ("C4216", "0603WAF3302T5E"),
    "51k": ("C23196", "0603WAF5102T5E"),
    "100k": ("C25803", "0603WAF1003T5E"),
    "120k": ("C25808", "0603WAF1203T5E"),
    "470k": ("C23178", "0603WAF4703T5E"),  # RC2 RA-002 E1; JLCPCB API 14-12-2026, basic
    "1M": ("C22935", "0603WAF1004T5E"),
}
R0805 = {"2.7k": ("C17530", "0805W8F2701T5E")}
R1206 = {"100": ("C17901", "1206W4F1000T5E")}
R2512 = {"100": ("C35218", "25121WF1000T4E")}  # RC2 RA-001 R4: 1 W at 70 °C (UNI-ROYAL datasheet); extended part
C0603 = {
    "100p": ("C14858", "CL10C101JB8NNNC"),
    "220p": ("C1603", "CL10B221KB8NNNC"),
    "1n": ("C1588", "CL10B102KB8NNNC"),
    "10n": ("C57112", "0603B103K500NT"),
    "100n": ("C14663", "CC0603KRX7R9BB104"),
    "1u": ("C15849", "CL10A105KB8NNNC"),
}
C0805 = {"10u": ("C15850", "CL21A106KAYNNNE"), "1u": ("C28323", "CL21B105KBFNNNE")}
C1206 = {"10u": ("C13585", "CL31A106KBHNNNE")}

FP = {
    "R0603": "Resistor_SMD:R_0603_1608Metric",
    "R0805": "Resistor_SMD:R_0805_2012Metric",
    "R1206": "Resistor_SMD:R_1206_3216Metric",
    "R2512": "Resistor_SMD:R_2512_6332Metric",
    "C0603": "Capacitor_SMD:C_0603_1608Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
}
_CAT = {"R0603": R0603, "R0805": R0805, "R1206": R1206, "R2512": R2512, "C0603": C0603, "C0805": C0805, "C1206": C1206}

PARTS: list[Part] = []


def add(*a, **k):
    PARTS.append(Part(*a, **k))


def passive(ref, size, value, a, b, sheet, dnp=False, note=""):
    kind = "R" if size.startswith("R") else "C"
    lcsc, mpn = _CAT[size][value]
    unit = "Ω" if kind == "R" else "F"
    add(ref, kind, f"{value}{unit}", FP[size], {"1": a, "2": b}, sheet, lcsc, mpn, "LISTING", dnp, note)


def nettie(ref, a, b, sheet, note):
    add(ref, "NetTie_2", "NetTie", "NetTie:NetTie-2_SMD_Pad0.5mm", {"1": a, "2": b}, sheet, status="DS", note=note)


def testpoint(ref, net, sheet):
    add(ref, "TestPoint", net, "TestPoint:TestPoint_Pad_D1.0mm", {"1": net}, sheet, status="DS", note="no BOM")


# =========================================================================== 1. power section
S = "power"
add(
    "J101",
    "Banana",
    "PWR_A",
    "MountingHole:MountingHole_6.4mm_M6_Pad",
    {"1": "PWR_A"},
    S,
    status="OPEN",
    note="M6-gat behouden (Vincent 13-12-2026): 4 mm-bus (M6) of M6/M5-bout met kabelschoen; part open (O-21)",
    extra={"assembly": "hand"},
)
add(
    "J102",
    "Banana",
    "PWR_B",
    "MountingHole:MountingHole_6.4mm_M6_Pad",
    {"1": "PWR_B"},
    S,
    status="OPEN",
    extra={"assembly": "hand"},
    note="idem (O-21)",
)
# F101 removed (Vincent, 13-12-2026): no fuse on the LC200; one central main fuse protects the bank (ADR-0004 #4 change)
for ref, net, what in (
    ("J103", "PWR_A", "R1 draad A"),
    ("J104", "RES_LO", "R1 draad B"),
    ("J105", "PWR_A", "R2 draad A"),
    ("J106", "RES_LO", "R2 draad B"),
):
    add(
        ref,
        "Wire",
        what,
        "lc200:SolderWire_2.5sqmm_D2.5mm_Pad6mm",
        {"1": net},
        S,
        status="DS",
        extra={"assembly": "hand"},
        note="2,5 mm2 massief/soepel koper direct gesoldeerd (Vincent 13-12-2026): gat 2,5 mm afgewerkt, pad 6 mm",
    )
# RES_LO is the drain of Q101 (resistor low end)
add(
    "Q101",
    "NMOS_TOLL",
    "IPT012N08N5",
    "Package_TO_SOT_SMD:Infineon_PG-HSOF-8-1",
    {"1": "GATE", "2": "ISO_GND", "3": "RES_LO"},
    S,
    "C531199",
    "IPT012N08N5",
    "DS",
    note="80 V, 1,2 mOhm@10 V / 1,7 mOhm@6 V max (25 C), VGS +-20 V, Ciss 13 nF",
)
add(
    "Q102",
    "NMOS_TOLL",
    "IPT012N08N5",
    "Package_TO_SOT_SMD:Infineon_PG-HSOF-8-1",
    {"1": "GATE", "2": "SRC_B", "3": "PWR_B"},
    S,
    "C531199",
    "IPT012N08N5",
    "DS",
    note="back-to-back met Q101",
)
add(
    "RS101",
    "Shunt4",
    "0.5mΩ",
    "lc200:R_Shunt_Isabellenhuette_BVS_3920_Kelvin",
    {"1": "ISO_GND", "2": "SRC_B", "3": "SHUNT_KP", "4": "SHUNT_KN"},
    S,
    "C466580",
    "BVS-M-R0005-1.0",
    "DS",
    note="manganine, 20+-50 ppm/K, 9 W@70 C; padlayout volgens datasheet (2 x 2,7 x 6,2 mm, spleet 5,6 mm)",
)
add(
    "D101",
    "TVS_Bi",
    "SMCJ26CA",
    "Diode_SMD:D_SMC",
    {"1": "RES_LO", "2": "PWR_B"},
    S,
    "C152084",
    "SMCJ26CA",
    "DS",
    note="drain-drain; V_RWM 26 V, V_C 42,1 V @ 35,7 A (alleen dat datasheetpunt, REVIEW-002 M1)",
)
nettie("NT101", "PWR_A", "VS_A", S, "Kelvin-spanningsmeting op het aansluitvlak van bus A (ADR-0009 #4)")
nettie("NT102", "PWR_B", "VS_B", S, "Kelvin-spanningsmeting op het aansluitvlak van bus B")
nettie("NT103", "RES_LO", "VS_DA", S, "drainpunt Q101 voor het grove V_DS-pad")
nettie("NT104", "ISO_GND", "ISO_DRV_GND", S, "retour gate driver aan de source van Q101 (ADR-0002)")
# gate driver
add(
    "U101",
    "UCC27511",
    "UCC27511DBVR",
    "Package_TO_SOT_SMD:SOT-23-6",
    {"1": "12V_ISO", "2": "GATE_H", "3": "GATE_L", "4": "ISO_DRV_GND", "5": "FAULT", "6": "GATE_EN"},
    S,
    "C191027",
    "UCC27511DBVR",
    "DS",
    note="split OUTH/OUTL; VDD 4,5-18 V (abs 20 V); interne UVLO 4,2 V te laag -> extern",
)
passive("R101", "R0603", "100", "GATE_H", "GATE", S, note="R_on: langzaam aan (ADR-0004 #2)")
passive("R102", "R0603", "2.2", "GATE_L", "GATE", S, note="R_off; tuningpart 2,2/4,7/10 Ohm (CA-33)")
passive("R103", "R0603", "10k", "GATE", "ISO_GND", S, note="gate pull-down, default-off")
add(
    "DZ101",
    "Zener",
    "BZT52C15",
    "Diode_SMD:D_SOD-123",
    {"1": "GATE", "2": "ISO_GND"},
    S,
    "C2104",
    "BZT52C15",
    "LISTING",
    note="V_GS-begrenzing 13,8-15,6 V",
)
passive("C101", "C0805", "1u", "12V_ISO", "ISO_DRV_GND", S, note="lokale buffer driver")
passive("C102", "C0603", "100n", "12V_ISO", "ISO_DRV_GND", S)
testpoint("TP101", "GATE", S)

# =========================================================================== 2. measurement chain
S = "measurement"
add(
    "U201",
    "INA181",
    "INA181A2IDBVR",
    "Package_TO_SOT_SMD:SOT-23-6",
    {"1": "I_FAST", "2": "ISO_AGND", "3": "INA_P", "4": "INA_N", "5": "VREF", "6": "3V3A"},
    S,
    "C2058784",
    "INA181A2IDBVR",
    "DS",
    note="gain 50; pinout DBV: OUT GND IN+ IN- REF VS",
)
passive("R201", "R0603", "10", "SHUNT_KP", "INA_P", S, note="gematcht ingangsfilter")
passive("R202", "R0603", "10", "SHUNT_KN", "INA_N", S, note="gematcht ingangsfilter")
passive("C201", "C0603", "10n", "INA_P", "INA_N", S, note="differentieel, tau 0,2 us")
passive("C202", "C0603", "100n", "3V3A", "ISO_AGND", S)
passive("R203", "R0603", "1k", "I_FAST", "I_ADC", S, note="anti-alias na het snelle pad")
passive("C203", "C0603", "10n", "I_ADC", "ISO_AGND", S)
# reference 1.65 V
passive("R204", "R0603", "10k", "3V3A", "VREF_DIV", S)
passive("R205", "R0603", "10k", "VREF_DIV", "ISO_AGND", S)
passive("C204", "C0603", "100n", "VREF_DIV", "ISO_AGND", S)
passive("R206", "R0603", "47", "VREF_OUT", "VREF", S, note="isolatie capacitieve last")
passive("C205", "C0603", "100n", "VREF", "ISO_AGND", S)
add(
    "U202",
    "OPAMP4",
    "TLV9064IDR",
    "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
    {
        "1": "VREF_OUT",
        "2": "VREF_OUT",
        "3": "VREF_DIV",
        "7": "VA_BUF",
        "6": "VA_BUF",
        "5": "VA_DIV",
        "8": "VDA_BUF",
        "9": "VDA_BUF",
        "10": "VDA_DIV",
        "14": "VB_BUF",
        "13": "VB_BUF",
        "12": "VB_DIV",
        "4": "3V3A",
        "11": "ISO_AGND",
    },
    S,
    "C388176",
    "TLV9064IDR",
    "DS",
    note="ch1 VREF-buffer, ch2-4 volgers voor de spanningsdelers",
)
passive("C206", "C0603", "100n", "3V3A", "ISO_AGND", S)
for i, (src, div, buf, adc) in enumerate(
    (
        ("VS_A", "VA_DIV", "VA_BUF", "V_A_ADC"),
        ("VS_DA", "VDA_DIV", "VDA_BUF", "V_DA_ADC"),
        ("VS_B", "VB_DIV", "VB_BUF", "V_B_ADC"),
    )
):
    n = 210 + 4 * i
    passive(f"R{n}", "R0603", "1M", src, div, S, note="deler 1M/51k naar VREF: +-30 V -> 0,1..3,0 V")
    passive(f"R{n + 1}", "R0603", "51k", div, "VREF", S)
    passive(f"C{n}", "C0603", "220p", div, "ISO_AGND", S, note="anti-alias 15 kHz")
    passive(f"R{n + 2}", "R0603", "1k", buf, adc, S)
    passive(f"C{n + 1}", "C0603", "10n", adc, "ISO_AGND", S)
# optional fine V_DS path (TS-DIAG-03, DNP)
add(
    "U203",
    "OPAMP2",
    "TLV9062IDR",
    "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    {
        "1": "VDSF_OUT",
        "2": "VDSF_N",
        "3": "VREF",
        "7": "VDSF_SPARE",
        "6": "VDSF_SPARE",
        "5": "ISO_AGND",
        "8": "3V3A",
        "4": "ISO_AGND",
    },
    S,
    "C398355",
    "TLV9062IDR",
    "DS",
    dnp=True,
    note="fijn V_DS-pad, inverterend x-8,3 rond VREF (+-198 mV); DNP in rev. A",
)
passive("R222", "R0603", "120k", "VS_DA", "VDSF_N", S, dnp=True)
passive("R223", "R0603", "1M", "VDSF_OUT", "VDSF_N", S, dnp=True)
passive("R224", "R0603", "1k", "VDSF_OUT", "VDSF_ADC", S, dnp=True)
passive("C222", "C0603", "10n", "VDSF_ADC", "ISO_AGND", S, dnp=True)
passive("C223", "C0603", "100n", "3V3A", "ISO_AGND", S, dnp=True)
# temperatures (TS-THERM-01)
for i, (j, dnp) in enumerate((("J201", False), ("J202", False), ("TH201", True))):
    node, adc = f"NTC{i + 1}_NODE", f"NTC{i + 1}_ADC"
    if j.startswith("J"):
        add(
            j,
            "Conn2",
            f"NTC{i + 1}",
            "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
            {"1": node, "2": "ISO_AGND"},
            S,
            status="OPEN",
            extra={"assembly": "hand", "side": "bottom"},
            note=f"bedrade NTC (10k, part OPEN) aan de onderzijde, door de klembehuizing op weerstand R{i + 1}; "
            "elektrisch geisoleerd: de weerstand ligt op CHASSIS (TS-SAFE-12); handmontage",
        )
    else:
        add(
            j,
            "Thermistor",
            "10k B3380",
            "Resistor_SMD:R_0603_1608Metric",
            {"1": node, "2": "ISO_AGND"},
            S,
            "C13564",
            "NCP18XH103F03RB",
            "LISTING",
            dnp=True,
            note="optionele NTC bij de FET's (DNP)",
        )
    passive(f"R{230 + 2 * i}", "R0603", "10k", "3V3A", node, S, dnp=dnp)
    passive(f"R{231 + 2 * i}", "R0603", "1k", node, adc, S, dnp=dnp)
    passive(f"C{230 + i}", "C0603", "100n", adc, "ISO_AGND", S, dnp=dnp)
nettie("NT201", "ISO_GND", "ISO_AGND", S, "analoge referentie aan het sterpunt (source Q101 / shunt)")
testpoint("TP201", "I_FAST", S)
testpoint("TP202", "VREF", S)

# =========================================================================== 3. hardware protection
S = "protection"
add(
    "U501",
    "COMP4",
    "TLV1704AIPWR",
    "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
    {
        "5": "TH_HI",
        "4": "I_FAST",
        "2": "OC_N",  # ch1: I > +trip
        "7": "I_FAST",
        "6": "TH_LO",
        "1": "OC_N",  # ch2: I < -trip
        "9": "UV_DIV",
        "8": "VREF",
        "14": "UVLO_OK",  # ch3: 12V_ISO above UVLO
        "11": "HB_DC",
        "10": "VREF",
        "13": "HB_OK",  # ch4: heartbeat present
        "3": "3V3A",
        "12": "ISO_AGND",
    },
    S,
    "C181596",
    "TLV1704AIPWR",
    "DS",
    note="open collector, t_pHL 460 ns @ 100 mV overdrive; pinout gelijk aan LM339",
)
passive("C501", "C0603", "100n", "3V3A", "ISO_AGND", S)
passive("R501", "R0603", "4.7k", "3V3A", "TH_HI", S, note="ladder 4,7k/33k/4,7k: +-51,4 A, ratiometrisch met VREF")
passive("R502", "R0603", "33k", "TH_HI", "TH_LO", S)
passive("R503", "R0603", "4.7k", "TH_LO", "ISO_AGND", S)
passive("C502", "C0603", "100n", "TH_HI", "ISO_AGND", S)
passive("C503", "C0603", "100n", "TH_LO", "ISO_AGND", S)
passive("R504", "R0603", "4.7k", "3V3_ISO", "OC_N", S)
passive("R505", "R0603", "10k", "3V3_ISO", "UVLO_OK", S)
passive("R506", "R0603", "10k", "3V3_ISO", "HB_OK", S)
passive("R507", "R0603", "100k", "12V_ISO", "UV_DIV", S, note="UVLO 100k/27k + 1M hysterese: 7,9 V op / 7,6 V af")
passive("R508", "R0603", "27k", "UV_DIV", "ISO_AGND", S)
passive("R509", "R0603", "1M", "UVLO_OK", "UV_DIV", S)
passive("C504", "C0603", "10n", "UV_DIV", "ISO_AGND", S)
passive("C505", "C0603", "100n", "HB_ISO", "HB_AC", S, note="AC-koppeling: statisch niveau geeft nooit HB_OK")
add(
    "D501",
    "BAT54S",
    "BAT54S",
    "Package_TO_SOT_SMD:SOT-23",
    {"1": "ISO_AGND", "2": "HB_DC", "3": "HB_AC"},
    S,
    "C47546",
    "BAT54S,215",
    "LISTING",
    note="ladingpomp; pinout uit KiCad-bibliotheek (1 A, 2 K, 3 COM), VERIFY datasheet",
)
passive("C506", "C0603", "100n", "HB_DC", "ISO_AGND", S)
passive("R510", "R0603", "100k", "HB_DC", "ISO_AGND", S, note="tau 10 ms: uit 2-6 ms na wegvallen heartbeat")
add(
    "U502",
    "DFF",
    "SN74LVC1G74DCUR",
    "Package_SO:VSSOP-8_2.3x2mm_P0.5mm",
    {
        "1": "ISO_DGND",
        "2": "3V3_ISO",
        "3": "FAULT_N",
        "4": "ISO_DGND",
        "5": "FAULT",
        "6": "FAULT_CLR_N",
        "7": "OC_N",
        "8": "3V3_ISO",
    },
    S,
    "C70285",
    "SN74LVC1G74DCUR",
    "DS",
    note="fault latch: /PRE zet, /CLR alleen door MCU; D=1 zodat een klokglitch nooit wist",
)
passive("C507", "C0603", "100n", "3V3_ISO", "ISO_DGND", S)
passive("R511", "R0603", "10k", "3V3_ISO", "FAULT_CLR_N", S, note="CLR inactief tijdens MCU-reset")
add(
    "U503",
    "AND3",
    "74LVC1G11W6-7",
    "Package_TO_SOT_SMD:SOT-23-6",
    {"1": "HB_OK", "2": "ISO_DGND", "3": "UVLO_OK", "4": "GATE_EN", "5": "3V3_ISO", "6": "GATE_CMD"},
    S,
    "C460526",
    "74LVC1G11W6-7",
    "DS",
    note="GATE_EN = HB_OK & UVLO_OK & GATE_CMD; IOFF",
)
passive("C508", "C0603", "100n", "3V3_ISO", "ISO_DGND", S)
passive("R512", "R0603", "100k", "GATE_CMD", "ISO_DGND", S, note="default-off tijdens MCU-reset")
add(
    "LED501",
    "LED",
    "red",
    "LED_SMD:LED_0603_1608Metric",
    {"1": "LED_R_K", "2": "3V3_ISO"},
    S,
    "C2286",
    "KT-0603R",
    "LISTING",
    note="vergrendelde fout, rechtstreeks uit de latch (TS-PROT-09)",
)
passive("R513", "R0603", "680", "LED_R_K", "FAULT_N", S)
testpoint("TP501", "OC_N", S)
testpoint("TP502", "HB_DC", S)
testpoint("TP503", "FAULT", S)

# =========================================================================== 4. isolated supply
S = "isolated_supply"
add(
    "F401",
    "Polyfuse",
    "nSMD020-30V",
    "Fuse:Fuse_1206_3216Metric",
    {"1": "AUX24", "2": "AUX24_MOD"},
    S,
    "C69680",
    "nSMD020-30V",
    "LISTING",
    note="kortgesloten module trekt de AUX-bus niet plat; 30 V",
)
passive("C401", "C1206", "10u", "AUX24_MOD", "SYS_GND", S, note="C_in DC/DC (aanbevolen >= 1 uF)")
add(
    "PS401",
    "DCDC_SIP4",
    "B2412S-1WR3",
    "lc200:DCDC_SIP4_P2.54mm",
    {"1": "SYS_GND", "2": "AUX24_MOD", "3": "ISO_DGND", "4": "12V_ISO"},
    S,
    "C5369469",
    "B2412S-1WR3",
    "DS",
    note="YLPTEC A2.1: Vin 21,6-26,4 V (surge 30 V), min. last 10%, Vo +-15%, C_load 560uF; 1 -Vin 2 +Vin 3 -Vo 4 +Vo",
)
passive("C402", "C0805", "10u", "12V_ISO", "ISO_DGND", S)
passive(
    "R401", "R0805", "2.7k", "12V_ISO", "ISO_DGND", S, note="minimale last: samen 8,9 mA >= 10 % van 84 mA (TS-ISO-04)"
)
passive("R402", "R0805", "2.7k", "12V_ISO", "ISO_DGND", S)
add(
    "D401",
    "TVS_Uni",
    "SMAJ15A",
    "Diode_SMD:D_SMA",
    {"1": "12V_ISO", "2": "ISO_DGND"},
    S,
    "C113958",
    "SMAJ15A",
    "LISTING",
    note="nullastbegrenzing: V_BR 16,7-18,5 V < 20 V abs. max driver",
)
add(
    "U401",
    "LDO",
    "TPS70933DBVR",
    "Package_TO_SOT_SMD:SOT-23-5",
    {"1": "12V_ISO", "2": "ISO_DGND", "3": None, "4": None, "5": "3V3_ISO"},
    S,
    "C89347",
    "TPS70933DBVR",
    "DS",
    note="Vin <= 30 V; EN open = aan (datasheet); C_out >= 2,2 uF",
)
passive("C403", "C0603", "1u", "12V_ISO", "ISO_DGND", S)
passive("C404", "C0805", "10u", "3V3_ISO", "ISO_DGND", S)
add(
    "FB401",
    "Ferrite",
    "600Ω@100MHz",
    "Inductor_SMD:L_0603_1608Metric",
    {"1": "3V3_ISO", "2": "3V3A"},
    S,
    "C1002",
    "GZ1608D601TF",
    "LISTING",
    note="analoge rail",
)
passive("C405", "C0805", "10u", "3V3A", "ISO_AGND", S)
passive("C406", "C0603", "100n", "3V3A", "ISO_AGND", S)
nettie("NT401", "ISO_AGND", "ISO_DGND", S, "digitale retour aan de analoge referentie; boomstructuur, geen lus")
# primary 3.3 V
passive(
    "R403", "R1206", "100", "AUX24_MOD", "LDOP_IN1", S, note="voorweerstand: deelt de dissipatie tijdens RS-485-zenden"
)
passive("R404", "R1206", "100", "LDOP_IN1", "LDOP_IN2", S, note="4 x 100 Ohm: LDO 40 K i.p.v. 108 K (CA-35)")
passive("R405", "R1206", "100", "LDOP_IN2", "LDOP_IN3", S)
passive("R406", "R1206", "100", "LDOP_IN3", "LDOP_IN", S)
add(
    "D402",
    "TVS_Uni",
    "OPEN",
    "Diode_SMD:D_SMA",
    {"1": "AUX24_MOD", "2": "SYS_GND"},
    S,
    status="OPEN",
    dnp=True,
    note="DNP-reservering AUX-transiënt (CA-40); V_RWM boven AUX max, V_C onder abs. max PS401/U402: part OPEN",
)
passive("C407", "C0805", "1u", "LDOP_IN", "SYS_GND", S)
add(
    "U402",
    "LDO",
    "TPS70933DBVR",
    "Package_TO_SOT_SMD:SOT-23-5",
    {"1": "LDOP_IN", "2": "SYS_GND", "3": None, "4": None, "5": "3V3_SYS"},
    S,
    "C89347",
    "TPS70933DBVR",
    "DS",
)
passive("C408", "C0805", "10u", "3V3_SYS", "SYS_GND", S)
testpoint("TP401", "12V_ISO", S)
testpoint("TP402", "3V3_SYS", S)

# =========================================================================== 5. communication
S = "communication"
DAISY = {
    "1": "AUX24",
    "2": "AUX24",
    "3": "SYS_GND",
    "4": "SYS_GND",
    "5": "RS485_A",
    "6": "RS485_B",
    "7": "HEARTBEAT",
    "8": "SYNC",
    "9": "RSV1",
    "10": "RSV2",
}
for ref in ("J301", "J302"):
    add(
        ref,
        "Conn2x5",
        "DAISY",
        "Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical",
        dict(DAISY),
        S,
        "C492442",
        "BH254V-10P",
        "LISTING",
        note="1:1 doorgelust (ADR-0007 #4); pinrating 3 A volgens catalogus, VERIFY (O-15)",
    )
add(
    "U302",
    "RS485",
    "SP3485EN-L/TR",
    "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    {
        "1": "RX_SYS",
        "2": "DE_SYS",
        "3": "DE_SYS",
        "4": "TX_SYS",
        "5": "SYS_GND",
        "6": "RS485_A",
        "7": "RS485_B",
        "8": "3V3_SYS",
    },
    S,
    "C8963",
    "SP3485EN-L/TR",
    "DS",
    note="half duplex, JLCPCB basic",
)
passive("C301", "C0603", "100n", "3V3_SYS", "SYS_GND", S)
for ref, line in (("D302", "RS485_A"), ("D303", "RS485_B")):
    add(
        ref,
        "TVS_Bi",
        "OPEN",
        "Diode_SMD:D_SMA",
        {"1": line, "2": "SYS_GND"},
        S,
        status="OPEN",
        dnp=True,
        note="DNP RS-485-transiënt (CA-40); bidirectioneel, V_RWM >= 12 V (CM -7..+12 V): part OPEN",
    )
passive("R301", "R0603", "100k", "DE_SYS", "SYS_GND", S, note="ontvangen als default")
add(
    "JP301",
    "Jumper",
    "TERM",
    "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    {"1": "RS485_A", "2": "TERM_A"},
    S,
    status="DS",
    note="terminatie alleen aan de uiteinden (ADR-0007 #7)",
)
passive("R302", "R0603", "120", "TERM_A", "RS485_B", S)
add(
    "JP302",
    "Jumper",
    "BIAS",
    "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    {"1": "3V3_SYS", "2": "BIAS_P"},
    S,
    status="DS",
    note="failsafe-bias op precies een node",
)
passive("R303", "R0603", "680", "BIAS_P", "RS485_A", S)
add(
    "JP303",
    "Jumper",
    "BIAS",
    "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    {"1": "BIAS_N", "2": "SYS_GND"},
    S,
    status="DS",
)
passive("R304", "R0603", "680", "RS485_B", "BIAS_N", S)
passive("R305", "R0603", "1k", "HEARTBEAT", "HB_SYS", S, note="3,3 V-CMOS heartbeat, stroombegrenzing")
passive("R306", "R0603", "100k", "HB_SYS", "SYS_GND", S, note="geen heartbeat zonder bron")
add(
    "U301",
    "ISO4_2F2R",
    "CA-IS3742LN",
    "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
    {
        "1": "3V3_SYS",
        "2": "SYS_GND",
        "3": "RX_SYS",
        "4": "HB_SYS",
        "5": "TX_SYS",
        "6": "DE_SYS",
        "7": "3V3_SYS",
        "8": "SYS_GND",
        "9": "ISO_DGND",
        "10": "3V3_ISO",
        "11": "DE_ISO",
        "12": "TX_ISO",
        "13": "HB_ISO",
        "14": "RX_ISO",
        "15": "ISO_DGND",
        "16": "3V3_ISO",
    },
    S,
    "C5347249",
    "CA-IS3742LN",
    "DS",
    note="2/2 kanalen, 3,75 kVrms; L-variant = default LOW (DE uit bij uitval ingangszijde)",
)
passive("C302", "C0603", "100n", "3V3_SYS", "SYS_GND", S)
passive("C303", "C0603", "100n", "3V3_ISO", "ISO_DGND", S)

# =========================================================================== 6. controller
S = "mcu"
add(
    "U601",
    "STM32C031K6T",
    "STM32C031K6T6",
    "Package_QFP:LQFP-32_7x7mm_P0.8mm",
    {
        "1": None,
        "2": None,
        "3": None,
        "4": "3V3_ISO",
        "5": "ISO_DGND",
        "6": "NRST",
        "7": "I_ADC",
        "8": "V_A_ADC",
        "9": "V_DA_ADC",
        "10": "V_B_ADC",
        "11": "NTC1_ADC",
        "12": "NTC2_ADC",
        "13": "NTC3_ADC",
        "14": "UV_DIV",
        "15": "VREF",
        "16": "VDSF_ADC",
        "17": None,
        "18": "GATE_CMD",
        "19": "TX_ISO",
        "20": None,
        "21": "RX_ISO",
        "22": None,
        "23": "DE_ISO",
        "24": "SWDIO",
        "25": "SWCLK",
        "26": "LED_Y_N",
        "27": "LED_G_N",
        "28": "HB_ISO",
        "29": "FAULT",
        "30": "FAULT_CLR_N",
        "31": "HB_OK",
        "32": "UVLO_OK",
    },
    S,
    "C5456169",
    "STM32C031K6T6",
    "DS",
    note="LQFP-32: 10 ADC-kanalen, USART1 met hardware-DE (PA12), TIM1_CH1 op GATE_CMD voor PDM, TIM3_CH1 op HB",
)
passive("C601", "C0603", "100n", "3V3_ISO", "ISO_DGND", S)
passive("C602", "C0603", "1u", "3V3_ISO", "ISO_DGND", S)
passive("C603", "C0603", "100n", "NRST", "ISO_DGND", S)
add(
    "J601",
    "Conn5",
    "SWD",
    "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",
    {"1": "3V3_ISO", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "ISO_DGND"},
    S,
    status="DS",
    dnp=True,
    note="programmeer-pads (pogo), niet bestukt",
)
add(
    "LED601",
    "LED",
    "yellow-green",
    "LED_SMD:LED_0603_1608Metric",
    {"1": "LED_G_K", "2": "3V3_ISO"},
    S,
    "C2289",
    "KT-0603YG",
    "LISTING",
    note="status",
)
passive("R601", "R0603", "680", "LED_G_K", "LED_G_N", S)
add(
    "LED602",
    "LED",
    "yellow",
    "LED_SMD:LED_0603_1608Metric",
    {"1": "LED_Y_K", "2": "3V3_ISO"},
    S,
    "C2287",
    "KT-0603Y",
    "LISTING",
    note="identify / thermische inhibit (TS-THERM-07)",
)
passive("R602", "R0603", "680", "LED_Y_K", "LED_Y_N", S)


# --------------------------------------------------------------------------- symbols
# name -> (prefix, [(pin, name, electrical type, side L/R)])
def _two(prefix, t="passive"):
    return (prefix, [("1", "1", t, "L"), ("2", "2", t, "R")])


SYMBOLS = {
    "R": _two("R"),
    "C": _two("C"),
    "Ferrite": _two("FB"),
    "Polyfuse": _two("F"),
    "Fuse": _two("F"),
    "Thermistor": _two("TH"),
    "Jumper": _two("JP"),
    "NetTie_2": _two("NT"),
    "Zener": ("DZ", [("1", "K", "passive", "L"), ("2", "A", "passive", "R")]),
    "TVS_Bi": ("D", [("1", "A1", "passive", "L"), ("2", "A2", "passive", "R")]),
    "TVS_Uni": ("D", [("1", "K", "passive", "L"), ("2", "A", "passive", "R")]),
    "LED": ("LED", [("1", "K", "passive", "L"), ("2", "A", "passive", "R")]),
    "BAT54S": ("D", [("1", "A", "passive", "L"), ("3", "COM", "passive", "L"), ("2", "K", "passive", "R")]),
    "Banana": ("J", [("1", "1", "passive", "R")]),
    "Wire": ("J", [("1", "1", "passive", "R")]),
    "TestPoint": ("TP", [("1", "1", "passive", "L")]),
    "Conn2": ("J", [("1", "1", "passive", "R"), ("2", "2", "passive", "R")]),
    "Conn5": ("J", [(str(i), str(i), "passive", "R") for i in range(1, 6)]),
    "Conn2x5": ("J", [(str(i), str(i), "passive", "L" if i % 2 else "R") for i in range(1, 11)]),
    "NMOS_TOLL": ("Q", [("1", "G", "input", "L"), ("3", "D", "passive", "R"), ("2", "S", "passive", "R")]),
    "Shunt4": (
        "RS",
        [
            ("1", "P1", "passive", "L"),
            ("3", "K1", "passive", "L"),
            ("2", "P2", "passive", "R"),
            ("4", "K2", "passive", "R"),
        ],
    ),
    "UCC27511": (
        "U",
        [
            ("6", "IN+", "input", "L"),
            ("5", "IN-", "input", "L"),
            ("1", "VDD", "power_in", "L"),
            ("4", "GND", "power_in", "L"),
            ("2", "OUTH", "output", "R"),
            ("3", "OUTL", "output", "R"),
        ],
    ),
    "INA181": (
        "U",
        [
            ("3", "IN+", "input", "L"),
            ("4", "IN-", "input", "L"),
            ("5", "REF", "input", "L"),
            ("6", "VS", "power_in", "L"),
            ("2", "GND", "power_in", "L"),
            ("1", "OUT", "output", "R"),
        ],
    ),
    "OPAMP4": (
        "U",
        [
            ("3", "+IN1", "input", "L"),
            ("2", "-IN1", "input", "L"),
            ("5", "+IN2", "input", "L"),
            ("6", "-IN2", "input", "L"),
            ("10", "+IN3", "input", "L"),
            ("9", "-IN3", "input", "L"),
            ("12", "+IN4", "input", "L"),
            ("13", "-IN4", "input", "L"),
            ("4", "V+", "power_in", "L"),
            ("11", "V-", "power_in", "L"),
            ("1", "OUT1", "output", "R"),
            ("7", "OUT2", "output", "R"),
            ("8", "OUT3", "output", "R"),
            ("14", "OUT4", "output", "R"),
        ],
    ),
    "OPAMP2": (
        "U",
        [
            ("3", "+IN1", "input", "L"),
            ("2", "-IN1", "input", "L"),
            ("5", "+IN2", "input", "L"),
            ("6", "-IN2", "input", "L"),
            ("8", "V+", "power_in", "L"),
            ("4", "V-", "power_in", "L"),
            ("1", "OUT1", "output", "R"),
            ("7", "OUT2", "output", "R"),
        ],
    ),
    "COMP4": (
        "U",
        [
            ("5", "+IN1", "input", "L"),
            ("4", "-IN1", "input", "L"),
            ("7", "+IN2", "input", "L"),
            ("6", "-IN2", "input", "L"),
            ("9", "+IN3", "input", "L"),
            ("8", "-IN3", "input", "L"),
            ("11", "+IN4", "input", "L"),
            ("10", "-IN4", "input", "L"),
            ("3", "V+", "power_in", "L"),
            ("12", "V-", "power_in", "L"),
            ("2", "OUT1", "open_collector", "R"),
            ("1", "OUT2", "open_collector", "R"),
            ("14", "OUT3", "open_collector", "R"),
            ("13", "OUT4", "open_collector", "R"),
        ],
    ),
    "DFF": (
        "U",
        [
            ("2", "D", "input", "L"),
            ("1", "CLK", "input", "L"),
            ("7", "~{PRE}", "input", "L"),
            ("6", "~{CLR}", "input", "L"),
            ("8", "VCC", "power_in", "L"),
            ("4", "GND", "power_in", "L"),
            ("5", "Q", "output", "R"),
            ("3", "~{Q}", "output", "R"),
        ],
    ),
    "AND3": (
        "U",
        [
            ("1", "A", "input", "L"),
            ("3", "B", "input", "L"),
            ("6", "C", "input", "L"),
            ("5", "VCC", "power_in", "L"),
            ("2", "GND", "power_in", "L"),
            ("4", "Y", "output", "R"),
        ],
    ),
    "DCDC_SIP4": (
        "PS",
        [
            ("2", "+VIN", "power_in", "L"),
            ("1", "-VIN", "power_in", "L"),
            ("4", "+VOUT", "power_out", "R"),
            ("3", "-VOUT", "power_out", "R"),
        ],
    ),
    "LDO": (
        "U",
        [
            ("1", "IN", "power_in", "L"),
            ("3", "EN", "input", "L"),
            ("2", "GND", "power_in", "L"),
            ("5", "OUT", "power_out", "R"),
            ("4", "NC", "no_connect", "R"),
        ],
    ),
    "RS485": (
        "U",
        [
            ("4", "DI", "input", "L"),
            ("3", "DE", "input", "L"),
            ("2", "~{RE}", "input", "L"),
            ("1", "RO", "output", "L"),
            ("8", "VCC", "power_in", "L"),
            ("5", "GND", "power_in", "L"),
            ("6", "A", "bidirectional", "R"),
            ("7", "B", "bidirectional", "R"),
        ],
    ),
    "ISO4_2F2R": (
        "U",
        [
            ("1", "VDDA", "power_in", "L"),
            ("2", "GNDA", "power_in", "L"),
            ("3", "VI1", "input", "L"),
            ("4", "VI2", "input", "L"),
            ("5", "VO3", "output", "L"),
            ("6", "VO4", "output", "L"),
            ("7", "ENA", "input", "L"),
            ("8", "GNDA", "power_in", "L"),
            ("16", "VDDB", "power_in", "R"),
            ("15", "GNDB", "power_in", "R"),
            ("14", "VO1", "output", "R"),
            ("13", "VO2", "output", "R"),
            ("12", "VI3", "input", "R"),
            ("11", "VI4", "input", "R"),
            ("10", "ENB", "input", "R"),
            ("9", "GNDB", "power_in", "R"),
        ],
    ),
    "STM32C031K6T": (
        "U",
        [("4", "VDD", "power_in", "L"), ("5", "VSS", "power_in", "L"), ("6", "PF2-NRST", "bidirectional", "L")]
        + [
            (str(n), nm, "bidirectional", "L")
            for n, nm in (
                (7, "PA0"),
                (8, "PA1"),
                (9, "PA2"),
                (10, "PA3"),
                (11, "PA4"),
                (12, "PA5"),
                (13, "PA6"),
                (14, "PA7"),
                (15, "PB0"),
                (16, "PB1"),
                (17, "PB2"),
            )
        ]
        + [
            (str(n), nm, "bidirectional", "R")
            for n, nm in (
                (18, "PA8"),
                (19, "PA9"),
                (21, "PA10"),
                (23, "PA12"),
                (24, "PA13"),
                (25, "PA14"),
                (26, "PA15"),
                (27, "PB3"),
                (28, "PB4"),
                (29, "PB5"),
                (30, "PB6"),
                (31, "PB7"),
                (32, "PB8"),
                (1, "PB9"),
                (2, "PC14"),
                (3, "PC15"),
                (20, "PC6"),
                (22, "PA11"),
            )
        ],
    ),
    "PWR_FLAG": ("#FLG", [("1", "pwr", "power_out", "L")]),
}


def nets() -> dict[str, list[tuple[str, str]]]:
    """net -> [(ref, pin)]"""
    out: dict[str, list[tuple[str, str]]] = {}
    for p in PARTS:
        for pin, net in p.pins.items():
            if net is not None:
                out.setdefault(net, []).append((p.ref, pin))
    return out


def net_sheets() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for p in PARTS:
        for net in p.pins.values():
            if net is not None:
                out.setdefault(net, set()).add(p.sheet)
    return out
