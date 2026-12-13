# LC200 rev. A RC2 — KiCad-projecten (in opbouw)

Gegenereerd uit `../kicad/tools/lc200_rc2.py` met `python3 ../kicad/tools/generate.py --rc2`. Niet met de hand
bewerken. ADR-0015 variant B, ontwerpbasis HW-010.

| Map | Project | Inhoud |
|---|---|---|
| `power/` | `lc200_power` | vermogensprint: schakelaar, shunt, gate driver, meetketen, volledige hardwarebeveiliging; J701 |
| `controller/` | `lc200_ctrl` | controllerprint: PS401, RS-485, isolator, daisy, MCU, SWD; J702 |

**Status:**
- **Stap 1 (gedaan):** de RC1-netlijst is zuiver gesplitst. Er is niets aan de schakeling veranderd, behalve
  J701/J702 (box header 2 × 13 met flatcable). ERC 0/0 op beide prints. Tests: `tests/test_rc2_split.py`.
- **Volgende stappen:**
  - de RA-001-correcties en de DfR-onderdelen uit HW-008, elk als eigen stap met tests;
  - daarna de layout.

**Flatcable-pinout (J701 = J702, rechte kabel):**

| Pin | Net |
|---|---|
| 1 | 12V_ISO |
| 2, 3, 8, 12, 16, 20, 25 | ISO_DGND |
| 4 | 3V3_ISO |
| 5 | GATE_CMD |
| 6 | FAULT_CLR_N |
| 7 | HB_ISO |
| 9 | FAULT |
| 10 | HB_OK |
| 11 | UVLO_OK |
| 13 | I_ADC |
| 14 | VREF |
| 15 | UV_DIV |
| 17 | V_A_ADC |
| 18 | V_DA_ADC |
| 19 | V_B_ADC |
| 21 | VDSF_ADC |
| 22 | NTC1_ADC |
| 23 | NTC2_ADC |
| 24 | NTC3_ADC |
| 26 | vrij |

**Waarom pin 26 vrij is:** een verkeerd geperste stekker legt pin n op 27 − n. 12V_ISO komt dan op de vrije pin 26.
De vermogensprint krijgt in dat geval geen 12V_ISO, en de gate driver blijft in UVLO.

## Stap 1b — controller (13-12)
RA-001 R4/R6/R8/R19 en de SATA-systeembus zijn verwerkt (HW-010 §9). J303 (SATA-voeding, haaks, handgesoldeerd)
gebruikt een placeholder-footprint; die wordt vervangen door de footprint van het gekochte onderdeel.

## Layout controller (13-12)
`python3 hardware/lc200/kicad/tools/layout_rc2_ctrl.py` plaatst, routeert (freerouting) en vult de massavlakken. De
gerouteerde `lc200_ctrl.kicad_pcb` is het artefact; `tools/check_all.sh` draait DRC met schematic parity. Omtrek
50 × 87,5 mm (was 42; verbreed met de vermogensprint, 13-12), gelijk aan de vermogensprint, op dezelfde vier staanders (HW-010 §9).
