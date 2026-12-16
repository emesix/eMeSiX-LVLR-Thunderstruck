# HW-011 — LC200 RC2: Design for Rework, implementatie en compliancematrix (13-12-2026)

Status: **geïmplementeerd in het schema van beide prints en in de controllerlayout.** De layout van de vermogensprint
is in uitvoering (plaatsing past, routing nog niet; HW-010 §9).
Geen claim over compliance of productierijpheid: deze matrix koppelt HW-008 aan de netlijst, niet aan een meting.

Basis: HW-008 (voorstel), besluit Vincent 13-12: *"Design for Rework is een harde ontwerpvoorwaarde voor RC2."*
Code: `lc200_rc2.py` (`controller_rc2`, `_controller_dfr`, `power_rc2`). Tests: `tests/test_rc2_dfr.py`,
`tests/test_pcb_rc2_ctrl.py::test_rework_items_are_reachable_from_the_top`, `tests/test_hw011_matrix.py`.

## 1. Regel: open is veilig

Elk scheidingselement in een veiligheidspad laat bij verwijderen of breuk een veilige toestand achter (gate uit,
latch blijft staan). Per element getest in `test_removing_a_safety_path_element_leaves_a_safe_state`.

| Element | Net dat overblijft | Waarom veilig | Bron |
|---|---|---|---|
| R105 | `DRV_IN_N` | IN− zwevend → OUT laag | UCC27511 SLUSAW9F, pinfunctietabel |
| R106 | `DRV_IN_P` | IN+ zwevend → OUT laag | idem |
| R107 | `DRV_VDD` | geen VDD → UVLO → OUT laag | idem |
| R407 | `3V3_ISO` | geen 3V3_ISO: latch en AND zonder voeding, driveringangen zweven → OUT laag | idem |
| R526 | `GATE_CMD` | R512 (100 kΩ) trekt GATE_CMD laag → GATE_EN laag | schema |
| R523 | `HB_ISO` | geen flanken in C505 → HB_DC zakt → HB_OK laag | schema |
| R527 | `FAULT_CLR_N` | R511 (10 kΩ, latchzijde) houdt /CLR hoog → latch niet te wissen | SN74LVC1G74 |

Nooit een scheidingselement op `OC_N`, `TH_HI`, `TH_LO`, `I_FAST`, `VREF_DIV`, `VREF_OUT` of het Kelvin-paar
(`SHUNT_KP/KN`, `INA_P/N`): `test_no_series_element_in_the_trip_path`, `test_nothing_on_the_kelvin_pair`.

### Bewuste afwijking: geen 0 Ω in VREF
HW-008 §3 vroeg een 0 Ω tussen de VREF-buffer en `VREF`. **Niet geplaatst.** `VREF` is ook de referentie van
comparatorkanaal 3 (−IN3, UVLO) en 4 (−IN4, heartbeat) van U501. Een open VREF laat die referentie zweven, en
dan zijn `UVLO_OK` en `HB_OK` niet gedefinieerd. Dat is niet veilig. Extern injecteren kan op TP202 nadat R206
(47 Ω, al in RC1) is gelift. Dat mag alleen zonder celvermogen.

**R206 open (RA-001 R22), opgelost 14-12 (besluit Vincent: eenvoudige oplossing):** R530 (10 kΩ) trekt `VREF`
naar 3V3A.
- Als R206 opent, komt `VREF` boven `UV_DIV` (2,55 V bij 12 V; 3,19 V bij de clamp van 15 V). `UVLO_OK` wordt dan
  laag, dus ook `GATE_EN`: de gate gaat uit.
- Met R206 heel trekt R530 7,8 mV door de 47 Ω. Dat geeft 0,3 A offset in de stroommeting (van 51 A trip).
- Getest in `test_open_r206_turns_the_gate_off`.
- De belasting van de REF-pin van de INA181 op `VREF` is niet uitgerekend. **Kwalificatie:** R206 liften op het
  prototype zonder celvermogen. Dan moet `VREF` (TP202) > 3,0 V zijn en `UVLO_OK` (TP507) laag.

### Resterende beperking van de software-reset (Vincent 14-12)
De latch wordt gewist met een puls uit de MCU (PB6 → R527 → `/CLR`). R527 is standaard 0 Ω, met de DNP-optie
R527 eruit en C527 erin (alleen een flank wist; RA-001 R7). **Beperking:** een defecte MCU die `/CLR` laag houdt,
maakt van elke trip een automatische herstart (auto-retry). De latch is in die foutsituatie dus **niet** volledig
autonoom foutdominant.
- De snelle trip zelf blijft werken: elke overstroom schakelt binnen de tripketen af.
- Bij een verlies van de heartbeat gaat `HB_OK` laag, en daarmee de gate uit.
- Detectie hoort bij de hoofdcontroller: herhaalde trips komen in de status.
- Ombouw naar de flank-variant (C527) kan op het prototype als dat nodig blijkt.

### RA-002 E1/E2 (opgelost 14-12)
- **E1:** R521 is 470 kΩ (was 10 kΩ). Een MCU-output verschuift de UVLO-drempel van 7,76 naar 7,41 V (hoog) of
  8,11 V (laag). Met 10 kΩ trad de UVLO nooit op.
- **E1, ADC:** de ADC (DS13867 Rev 4, R_AIN max 50 kΩ) leest via een ladingsbuffer C605 (100 nF) aan de pin.
  Daarmee is het delingsfout per conversie < 10⁻⁴, de daling bij 1 kHz < 0,5 % en de lekfout ~2 % (typische
  waarde), met τ = 47 ms. Een buffer-opamp is niet nodig.
- **E2:** PB4 luistert via R605 (10 kΩ, controller) naar de heartbeat. Hij kan VO2 niet meer direct overstemmen.
- Tests: `test_mcu_output_cannot_defeat_the_uvlo`, `test_adc_reads_the_uvlo_divider_through_a_charge_reservoir`,
  `test_mcu_only_listens_to_the_heartbeat`.

## 2. Beide printen afzonderlijk op de werkbank

**Vermogensprint alleen** (geen flatcable): zwevende labvoeding 12 V op TP401 (`12V_ISO`) en TP406 (`ISO_DGND`),
**zonder celvermogen** voor de eerste test. U401 maakt `3V3_ISO`. De trip-keten (U501 → U502 → U503 → U101) zit
volledig op de print en werkt zonder MCU. Zonder kabel geldt: `GATE_CMD` laag (R512), geen heartbeat (`HB_OK`
laag), `/CLR` hoog (R511). De gate blijft dus uit tot TP510 (`GATE_CMD`) en TP511 (`HB_ISO`) bewust worden
aangestuurd. Getest in `test_power_board_can_be_tested_alone_with_its_protection_active`.

Alle 26 testpads van de vermogensprint zitten op de **onderkant**, in het lichaamsgebied (tussen de
frameplatforms). Op de werkbank ligt de print los van het frame en is die kant vrij bereikbaar. In de stack zijn ze
niet bereikbaar, maar de bovenkant is dat ook niet, want daar zit de controller. Getest in
`tests/test_pcb_rc2_power.py::test_test_pads_on_the_bench_side`.

**Controller alleen:** 24 V AUX via J303 voedt PS401 (`12V_ISO`, TP414) en de LDO-keten (TP410/TP411, TP402).
`3V3_ISO` komt normaal van U401 op de vermogensprint. Op de bank gaat er een zwevende 3,3 V op TP413 met TP415
(`ISO_DGND`) als massa. TP413 heeft een silkwaarschuwing (HW-008 regel 6). SWD J601 is bestukt. Getest in
`test_controller_can_be_tested_alone`.

## 3. Per functieblok: meten, isoleren, corrigeren, vervangen

| Blok | Meten | Isoleren | Corrigeren | Vervangen |
|---|---|---|---|---|
| Gate drive (U101) | TP101 `GATE`, TP104 `GATE_H`, TP105 `GATE_L`, TP106 scoopmassa; TP102/TP103 ingangen | R105, R106, R107 uitnemen | IN+ extern op TP103, alleen zonder celvermogen; driverstroom via R107 | U101 SOT-23-6, hete lucht |
| Vermogenstrap (Q101, D101) | TP101, V_DS-meting | n.v.t. (stroombaan) | DNP-snubber R104/C103 over D101 (O-39) | Q101/D101 hete lucht; let op klasse 1 (koper) |
| Trip-keten (U501–U503) | TP501 `OC_N`, TP503 `FAULT`, TP504 `TH_HI`, TP505 `TH_LO`, TP506 `UV_DIV`, TP507 `UVLO_OK`, TP508 `HB_OK`, TP509 `GATE_EN`, TP510 `GATE_CMD`, TP502 `HB_DC`, TP512 `FAULT_CLR_N` | MCU per lijn los: R520–R526, R527 | /CLR-optie R527 → C527 (R7); DNP POR D502/R529/C509 (R17), pas na meting van de tripvertraging | U501 SOIC-14, U502/U503 SOT-23 |
| Meting (U201–U203) | TP201 `I_FAST`, TP202 `VREF`, TP203 `VDSF_SPARE` | R206 liften (zie §1, alleen zonder celvermogen) | VREF extern op TP202; reservekanaal U203 | INA181/TLV9064/TLV9062 |
| MCU (U601) | SWD J601, LED601/602, J603 reserve-I/O | R520–R527 aan de vermogensprintzijde; flatcable eraf | firmware via SWD; bodge via J603 (PB2/PA11 analoog) | hele controllerprint wisselen (stapelbaar) |
| Communicatie SYS (U302, U301) | TP301–TP303 SYS-zijde, TP304–TP306 celzijde | JP301–JP303 | bias R303/R304, pull-up R307, terminatie | U301/U302 |
| Voeding SYS (U402) | TP410 `AUX24_MOD`, TP411 `LDOP_IN`, TP402 `3V3_SYS`, TP412 scoopmassa | R408 uitnemen | rail extern op TP402; DNP SIP-3 U403 als R4/R5 thermisch tegenvalt | U402, R403–R406 (2512) |
| Voeding cel (PS401, U401) | TP414/TP401 `12V_ISO`, TP403 `3V3_ISO`, TP404 `3V3A`, TP405/TP406 scoopmassa's | R407 uitnemen | rail extern op TP403/TP413 | U401, PS401 (SIP-4, handgesoldeerd) |
| Thermiek | DNP TH601 met R603/C604 op PB2 | — | — | — |
| Massa (R9) | TP405 `ISO_AGND`, TP406 `ISO_DGND`, TP106 `ISO_DRV_GND` | NT401 nu op het sterpunt `ISO_GND` | — | — |

## 4. Compliancematrix HW-008 §3 → implementatie

Kolommen: *Onderdelen* en *Testpads* zijn referenties in de netlijst; *Netten* staan tussen backticks. De test
`tests/test_hw011_matrix.py` controleert per rij dat elke referentie op de genoemde print bestaat, dat elk net er
bestaat en dat elk testpad op een genoemd net zit.

| ID | HW-008-voorziening | Print | Onderdelen | Testpads | Netten | Status |
|---|---|---|---|---|---|---|
| D1 | 0 Ω in FAULT → IN− en GATE_EN → IN+, testpads aan beide zijden | power | R105 R106 | TP102 TP103 TP503 TP509 | `DRV_IN_N` `DRV_IN_P` `FAULT` `GATE_EN` | gedaan |
| D2 | 0 Ω tussen 12V_ISO en driver-VDD | power | R107 C101 C102 | TP401 | `DRV_VDD` `12V_ISO` | gedaan |
| D3 | testpads GATE_H, GATE_L, ISO_DRV_GND | power | U101 | TP104 TP105 TP106 | `GATE_H` `GATE_L` `ISO_DRV_GND` | gedaan |
| D4 | DNP-snubber over D101 (1210 C + 1206 R) | power | R104 C103 D101 | — | `SNUB` `RES_LO` `PWR_B` | gedaan (DNP) |
| D5 | testpads TH_HI, TH_LO, UV_DIV, UVLO_OK, HB_OK, GATE_EN, GATE_CMD | power | U501 U503 | TP504 TP505 TP506 TP507 TP508 TP509 TP510 | `TH_HI` `TH_LO` `UV_DIV` `UVLO_OK` `HB_OK` `GATE_EN` `GATE_CMD` | gedaan |
| D6 | /CLR-optie: 0 Ω plus DNP-RC (R7) | power | R527 C527 R511 | TP512 | `FAULT_CLR_N` `FAULT_CLR_N_MCU` | gedaan (C527 DNP; R511 latchzijde) |
| D7 | 0 Ω VREF-buffer → VREF, met testpad | power | R206 R530 | TP202 | `VREF` `VREF_OUT` | **afwijking** (§1): R206 is het scheidingspunt, geen extra 0 Ω; R530 maakt open veilig (R22) |
| D8 | reservekanaal U203 naar een pad | power | U203 | TP203 | `VDSF_SPARE` | gedaan |
| D9 | serie-R op FAULT, UV_DIV, VREF, HB_ISO, HB_OK, UVLO_OK, GATE_CMD (R3) | power | R520 R521 R522 R523 R524 R525 R526 | TP511 | `FAULT_MCU` `UV_DIV_MCU` `VREF_MCU` `HB_ISO_MCU` `HB_OK_MCU` `UVLO_OK_MCU` `GATE_CMD_MCU` | gedaan; HB_ISO 1 kΩ (C505-ladingspomp); UV_DIV 470 kΩ (RA-002 E1) |
| D10 | padrij 2 × 4, 1,27 mm (DNP), PB9 PC14 PC15 PB2 PC6 PA11 + 3V3_ISO + ISO_DGND | ctrl | J603 U601 | — | `IO_PB9` `IO_PC14` `IO_PC15` `IO_PB2` `IO_PC6` `IO_PA11` | gedaan (DNP); ADC op PB2/PA11 bevestigd (DS13867 Rev 3) |
| D11 | SWD J601 bestukt | ctrl | J601 | — | `SWDIO` `SWCLK` `NRST` | gedaan (C22438102, handmontage) |
| D12 | bias 390 Ω (R6), pull-up RX_SYS (R8) | ctrl | R303 R304 R307 | — | `RS485_A` `RS485_B` `RX_SYS` | gedaan |
| D13 | testpads TX/RX/DE aan beide zijden van U301 | ctrl | U301 | TP301 TP302 TP303 TP304 TP305 TP306 | `TX_SYS` `RX_SYS` `DE_SYS` `TX_ISO` `RX_ISO` `DE_ISO` | gedaan |
| D14 | 0 Ω op de uitgang van U401, testpad railzijde | power | R407 U401 C404 | TP403 | `3V3_ISO_REG` `3V3_ISO` | gedaan |
| D15 | 0 Ω op de uitgang van U402, testpad railzijde | ctrl | R408 U402 C408 | TP402 | `3V3_SYS_REG` `3V3_SYS` | gedaan |
| D16 | R4: weerstanden LDO-keten | ctrl | R403 R404 R405 R406 | — | `AUX24_MOD` `LDOP_IN` | gedaan als **4 × 2512** (besluit Vincent 13-12), niet 6 × 1206 |
| D17 | DNP SIP-3 78xx-module, AUX24_MOD → LDOP_IN-zijde, met 0 Ω-keuze | ctrl | U403 R403 R408 | — | `AUX24_MOD` `3V3_SYS_REG` | gedaan (DNP); de module voedt 3V3_SYS_REG direct, de keuze is R403 eruit |
| D18 | testpads AUX24_MOD, LDOP_IN, 3V3A, scoopmassa per massanet | beide | — | TP410 TP411 TP412 TP415 TP404 TP405 TP406 | `AUX24_MOD` `LDOP_IN` `3V3A` `SYS_GND` `ISO_AGND` `ISO_DGND` | gedaan |
| D19 | DNP 0603-NTC met deler onder de MCU naar reserve-ADC | ctrl | TH601 R603 C604 | — | `IO_PB2` | gedaan (DNP, C13564) |
| D20 | injectiepunten met silkwaarschuwing (regel 6) | beide | — | TP413 TP403 TP401 | `3V3_ISO` `12V_ISO` | gedaan: TP413 (silk bovenkant controller), TP401 (silk onderkant vermogensprint) |
| D21 | testpads en reserve-I/O fysiek bereikbaar | ctrl | J601 J603 R408 U403 | TP301 TP413 | `3V3_ISO` | gedaan: bovenkant, buiten barrière en staanders (`test_rework_items_are_reachable_from_the_top`) |
| D22 | massaretour driver naar het sterpunt (R9) | power | NT401 NT104 NT201 | TP106 | `ISO_GND` `ISO_DGND` | gedaan |
| D23 | DNP power-on-preset van de latch (R17) | power | D502 R529 C509 | TP501 | `POR_N` `OC_N` | gedaan (DNP); alleen bestukken na meting van de tripvertraging |

## 5. Releasepoort: werkelijke connectorfootprints

Vóór productievrijgave, op de tekening of het fysieke onderdeel (besluit Vincent 13-12):

| Ref | Onderdeel | Footprint nu | Te controleren |
|---|---|---|---|
| J303 | SATA-voeding male, haaks, THT | `lc200:SATA_Power_15P_Male_Horizontal` | **gesloten 16-12 (HW-016 §10):** Hanbo SATA-019M-15PS1BY (C56202643), THT-footprint volgens tekening rev A4; voorkant 2,80 mm over de rand (oren vrij van de M3-koppen) |
| J701/J702 | Samtec TSW-1xx-07-L-D / CES-1xx-01-S-D (HW-016) | `PinHeader_2x07/2x06_P2.54mm_Vertical` | **gesloten 16-12 (HW-016 §10):** CES-1xx-01-S-D aan de onderzijde van de controller + TSW-1xx-07; zelfde gatenpatroon |
| J601 | PZ1.27-1x5P ZZ, C22438102 | `PinHeader_1x05_P1.27mm_Vertical` | **gecontroleerd 16-12 op tekening:** boring 0,65 = aanbevolen Ø 0,65 (Hanxia p. 1) |
| PS401 | YLPTEC B2412S-1WR3 | `DCDC_SIP4` (RC1) | **gecontroleerd 16-12 op tekening:** steek 2,54, Ø 1,0, pinvolgorde; hoogte 10,0 + 0,5 (YLPTEC rev A2.1 p. 4) |
| U403 | DNP SIP-3, 78xx-compatibel (nog te kiezen) | `RECOM_R-78E-0.5_THT` | **gecontroleerd 16-12 op tekening:** 1 Vin, 2 GND, 3 Vout = netten (RECOM rev 9/2025 p. 3) |

Elke rij blijft open tot de maat met een schuifmaat of de tekening is gecontroleerd en hier is vastgelegd.
