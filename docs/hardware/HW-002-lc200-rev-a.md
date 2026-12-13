# HW-002 — LC200 universele geïsoleerde AC/DC-schakelprint, rev. A (12-12-2026)

> **Bijgewerkt 13-12-2026 (prioriteit prototype):** layout, routing en JLCPCB-pakket staan in **HW-007**. Nieuwe
> meetgegevens van het weerstandspaar (gemeten / afgeleid / voorgesteld) staan in HW-007 §2.1. Wijzigingen in dit
> document zijn gemarkeerd met *(13-12)*.

Status: **GO voor KiCad-ontwikkeling** (gebruiker, 12-12-2026). Schema, componentkeuze en een **voorlopige**
plaatsing. **Geen productieorder**; eerst twee prototypes (ADR-0001, ADR-0007 §10). Contour, montagegaten,
buspositie en mechanische steun volgen na de 3D-scan van de fysieke assemblage.

Labels zoals in HW-001: **[F]** fysiek vastgesteld, **[B]** berekend (met test), **[A]** aangenomen, **[V]** te verifiëren.
Componentstatus: **DS** = pinout en kernwaarden gelezen in de fabrikantdatasheet (bron in §7), **LISTING** = alleen
catalogusattributen gecontroleerd (JLCPCB-API, 12-12-2026), **OPEN** = geen part gekozen, footprint is een plaatshouder.

## 1. Fysieke basis (foto's 12-12-2026)
- [F] Alle twintig weerstanden zijn binnen, opdruk **"100W 1.2ΩJ"** (1,2 Ω, ±5 %): komt overeen met `Bank` in `params.py`.
- [F] **Tien paren passen op het GoodWe-koellichaam**, in een **gemengde oriëntatie**: een rij van 3 paren dwars, 2 × 2 paren
  langs in het midden, en weer 3 paren dwars (op de andere foto's 90° gedraaid: 3 langs aan beide zijden, 2 × 2 dwars in het midden).
  De lippen wijzen afwisselend naar binnen en naar buiten.
- Dit vervangt het rekenmodel van HW-001 §3 als bewijs dat er 10 cartridges passen. De lip-nesting uit `layout.py` blijft
  alleen een rechthoekmodel. De gemengde oriëntatie is de reden voor de eis dat **één PCB zowel recht als 90° gedraaid**
  te monteren is (TS-MECH-07).
- [V] Maten van de weerstanden (HW-01), het bruikbare vlak (HW-05) en de definitieve posities: na de 3D-scan.
- *(13-12)* [F] Gemeten door Vincent: profiel 15 × 15 mm, behuizing 60 mm, lip 6 mm, paar 41,99 mm breed, 85 mm
  inclusief draden, gaten Ø 3,5 mm. Afgeleide hartafstanden 44,2 mm (langs) en 35,7 mm (dwars). Tabel en
  gatcoördinaten in HW-007 §2.1. **Montageconcept gewijzigd:**
  - een klembehuizing drukt de weerstanden op het koellichaam en draagt de print;
  - de print mag breder en langer zijn dan het paar; de grens van 45 × 82 mm vervalt;
  - er is 1–2 mm ruimte onder de print;
  - er komt een NTC per weerstand aan de onderzijde, door de klembehuizing heen;
  - de print draagt geen klemkracht;
  - de bestukking is enkelzijdig.

## 2. Werkwijze en bestanden
| Bestand | Inhoud |
|---|---|
| `hardware/lc200/kicad/tools/lc200_design.py` | **enige bron**: onderdelen, waarden, LCSC, status, pin → net |
| `hardware/lc200/kicad/tools/generate.py` | genereert `lc200.kicad_sym`, `lc200.pretty/`, de zes bladen, de BOM en (met `--pcb`) de plaatsing |
| `hardware/lc200/kicad/tools/check_netlist.py` | vergelijkt de door KiCad geëxporteerde netlijst met de bron |
| `hardware/lc200/kicad/bom/` | `lc200_bom_jlcpcb.csv` (JLCPCB-formaat) en `lc200_bom_full.csv` (met status en DNP) |
| `src/thunderstruck/lc200_rev_a.py` + `tests/test_lc200_rev_a.py` | rekenclaims van dit document en de netlijstregels |

Opnieuw genereren: `python3 hardware/lc200/kicad/tools/generate.py --pcb` (system-python vanwege pcbnew).
Het schema is **labelgebaseerd** (elke pin een kort draadje met netlabel): goed te reviewen per blok, maar nog
geen getekend schema. Wie in KiCad verder tekent, moet de generator daarna niet meer gebruiken voor de bladen,
of de wijzigingen eerst terugzetten in `lc200_design.py`.

Controles (12-12-2026): KiCad ERC **0 meldingen**; netlijst KiCad = bron (**90 netten**, test
`test_committed_schematic_matches_design`); DRC op de plaatsing: alleen niet-gerouteerde verbindingen en
silkscreen-overlap (geen clearance of kortsluiting).

## 3. Ontwerpbesluiten in rev. A
| # | Besluit | Reden |
|---|---|---|
| 1 | **STM32C031K6T6 (LQFP-32)** in plaats van STM32C011F6P6 (TSSOP-20) | 10 ADC-kanalen, USART met hardware-DE, timerkanalen voor PDM en heartbeat, plus 7 logische I/O: past niet in de 16 I/O van TSSOP-20 |
| 2 | **UCC27511: aparte OUTH/OUTL** | R_on 100 Ω en R_off 2,2 Ω zonder diode (ADR-0004 #2) |
| 3 | **Externe UVLO** op de 12 V-gatevoeding (comparator) | interne UVLO van de driver max 4,65 V ligt onder het laagste R_DS(on)-specificatiepunt (6 V) (TS-PROT-12) |
| 4 | **GATE_EN = HB_OK ∧ UVLO_OK ∧ GATE_CMD** (74LVC1G11), **FAULT op IN−** van de driver | elke voorwaarde afzonderlijk zet de gate uit; de latch werkt zonder logica rechtstreeks op de driver |
| 5 | **Fault-latch 74LVC1G74 met D = 1, CLK = 0** | een klokglitch kan een fout nooit wissen; wissen alleen via /CLR door de MCU (ADR-0004 #1) |
| 6 | **CA-IS3742LN (default LOW)** in plaats van de H-variant | valt de ingangszijde weg, dan blijft DE laag: een dode module blokkeert de bus niet (F-06/F-10). Heartbeat is een pulstrein, dus het default-niveau is ongevaarlijk |
| 7 | **SYNC niet over de barrière** (ADR-0003 optie A: broadcast-frame als trigger; optie C: tijdstempels) | 2/2-isolator is vol (O-30); de SYNC-lijn blijft 1:1 doorgelust voor later. Voorstel, veto mogelijk |
| 8 | **Knooppuntmeting enkelzijdig** (V_A, V_DA, V_B tegen ISO_AGND, deler 1 MΩ/51 kΩ naar VREF, opamp-volgers) | in aan-toestand is de common-mode van een verschilversterker ≈ V_A; enkelzijdig geeft hetzelfde resultaat met minder precisieweerstanden. V_AB = V_A − V_B, V_weerstand = V_A − V_DA, grof V_DS = V_DA − V_B (TS-DIAG-02) |
| 9 | **Deler 1 MΩ** (O-11) | terugvoeding in een onbestookte rail < 40 µA (TS-MEAS-07); topologieverificatie blijft sluitend met ~2,1 MΩ over een open cel (model, `test_rev_a_divider_impedance…`) |
| 10 | **Heartbeat via AC-koppeling + ladingpomp + comparator** | statisch hoog of laag geeft nooit HB_OK; uit 2–6 ms na het wegvallen |
| 11 | **Massaboom met net ties**: ISO_GND (source Q101/shunt) → ISO_DRV_GND, ISO_GND → ISO_AGND → ISO_DGND | ADR-0002; boomstructuur, geen massalus via de ties |
| 12 | **Primaire 3,3 V uit 24 V met LDO + 4 × 100 Ω voorweerstand** *(13-12, CA-35; was 2 × 100 Ω)* | LDO ~40 K bij continu zenden (θJA 212,1 K/W, SBVS186H). *Correctie 13-12 (RA-001 R4): het maximum ligt bij ~26 mA en geeft 0,268 W ≈ 57 K (71 K bij +10 % AUX); weerstanden 0,36 W bij LDO-kortsluiting* |
| 13 | **Shunt-footprint met Kelvin-taps op de binnenrand** van de pads, met net-tie-padgroepen | padlayout volgens de Isabellenhütte-datasheet; sense loopt niet door de vermogenskoper |
| 14 | *(13-12, Vincent)* **Bus: M6-gat Ø 6,4 behouden** (4 mm-bus met M6-draad of M6/M5-bout met kabelschoen; part O-21). **Geen modulezekering op de print**: één centrale hoofdzekering (ADR-0004 #4 gewijzigd). **Weerstandsaansluiting: 2,5 mm² direct gesoldeerd**, gat 2,5 mm, pad 6 mm | flexibele, door Vincent gemaakte verbindingen; de busbars (Legrand 12 × 4 mm, M5) worden apart gekwalificeerd |
| 15 | **FET-koeling via PCB-koper**, geen beugel. **Aanvulling HDA-002 (CA-33, *(13-12)* in de layout: B.Mask-vensters onder Q101/Q102, HW-007 §4):** PCB-koper + via's zijn het minimale pad; een elektrisch isolerende DNP-thermische interface naar CHASSIS wordt mechanisch gereserveerd en alleen bestukt als de prototypemeting dat vraagt | O-35: geen extra hardware zonder meting; de reservering is geen BOM-uitbreiding |

## 4. Blokken (elk een eigen schemablad)

### 4.1 Vermogenssectie (`power.kicad_sch`)
J101/J102 (bus A/B, M6-gat) → *(13-12: F101 vervallen, RES_HI = PWR_A)* → twee weerstanden (aansluitingen
J103–J106) → RES_LO = drain Q101. Q101/Q102 IPT012N08N5 back-to-back, shunt RS101 tussen de sources (S1 = ISO_GND,
S2 = SRC_B). TVS D101 SMCJ26CA drain–drain. Kelvin-taps met net ties: VS_A en VS_B op de busvlakken (ADR-0009 #4),
VS_DA op de drain van Q101. Gate driver U101 met R101 (aan) en R102 (uit), gate pull-down R103, zener DZ101 15 V.
- [B] Aan: Miller-interval ≈ 1,0 µs; uit: ≈ 0,16 µs, ruim onder de 1,0 µs die het trip-model aanneemt (`TripChain`).
- [V] Lusinductantie, stroomverdeling over beide weerstanden, koperdoorsnede RES_LO/PWR_B over de printlengte (layout).

### 4.2 Meetketen (`measurement.kicad_sch`)
INA181A2 (gain 50) met gematcht filter 10 Ω/10 nF; snel signaal I_FAST naar de comparators, daarna anti-alias
1 kΩ/10 nF naar de ADC. VREF = 3V3A/2, gebufferd (TLV9064 kanaal 1, 47 Ω isolatie). Drie knooppuntdelers met
volgers. Fijn V_DS-pad (TLV9062, ×−8,3 rond VREF, ±198 mV) bestukt als **DNP** (TS-DIAG-03). NTC1/NTC2 *(13-12: bedrade NTC's in THT-pads aan de onderzijde, handmontage; was JST-PH)* via JST-PH
op de weerstanden, NTC3 bij de FET's als DNP.
- [B] Deler: ±30 V → 0,114…3,026 V, 16,6 mV/LSB. Stroomkanaal: zie TS-MEAS-03 (`sense.py`).
- [V] De **NTC's op de weerstanden liggen op CHASSIS-potentiaal**: een geïsoleerde uitvoering is nodig en die isolatie
  hoort bij de isolatiebewaking (TS-SAFE-12). Type nog niet gekozen.

### 4.3 Hardwarebeveiliging (`protection.kicad_sch`)
TLV1704 (open collector, t_pHL 460 ns bij 100 mV overdrive): kanaal 1/2 = window op I_FAST (ladder 4,7k/33k/4,7k),
kanaal 3 = UVLO, kanaal 4 = heartbeat. Window-uitgangen wired-OR op /PRE van de latch. Rode LED rechtstreeks uit
/Q (TS-PROT-09).
- [B] Trip ±51,4 A, ratiometrisch met VREF; UVLO 7,93 V op / 7,60 V af, tussen het R_DS(on)-specificatiepunt (6 V)
  en de laagste rail (10,1 V); heartbeat-timeout 1,9–6,0 ms (hold-spanning 2,0–3,0 V [A]).
- [V] Hold-spanning van de ladingpomp en de minimale heartbeatfrequentie (eis voor de controllersoftware, TS-PROT-11).

### 4.4 Geïsoleerde voeding (`isolated_supply.kicad_sch`)
F401 polyfuse (200 mA hold, 30 V) → B2412S-1WR3 (1500 VDC) → 12V_ISO voor de driver en de LDO TPS70933 → 3V3_ISO,
ferriet → 3V3A. Minimale last R401/R402 2 × 2,7 kΩ, nullastbegrenzing SMAJ15A (V_BR 16,7–19,2 V, onder de 20 V abs. max van de driver; V_C bij volle piekstroom
24,4 V, dus de klem beschermt alleen tegen de zwakke overshoot van de DC/DC zonder last, niet tegen een harde surge [V]). Primair: 4 × 100 Ω *(13-12, CA-35)* + TPS70933 → 3V3_SYS. *(13-12)* DNP-footprints D302/D303 (RS-485) en D402 (AUX) zonder part (CA-40).
- [B] Minimale last 8,9 mA bij 12 V (≥ 10 % van 84 mA); bij de laagste rail 7,5 mA, de LDO-last moet ~1 mA aanvullen [V, O-03].
- [B] Primaire LDO: 0,10 W in rust, **0,51 W tijdens zenden** (40 mA [A]); voorweerstanden 0,16 W elk. Thermisch alleen
  acceptabel bij een lage zend-duty; meten op het prototype [V].

### 4.5 Communicatie (`communication.kicad_sch`)
Twee BH254V-10P (2 × 5, 2,54 mm) 1:1 doorgelust. Voorstel pinout (O-15): 1–2 AUX24, 3–4 SYS_GND, 5 RS485_A,
6 RS485_B, 7 HEARTBEAT (3,3 V-CMOS), 8 SYNC, 9–10 reserve. SP3485 (basic part), terminatie en failsafe-bias via
soldeerbruggen (alleen aan de uiteinden, ADR-0007 #7). CA-IS3742LN: zijde A = SYS_GND (RX, HB in; TX, DE uit),
zijde B = cel.
- [V] Pinrating van de header (catalogus 3 A, aanname AuxBus), signaalintegriteit van HEARTBEAT over 40 modules.

### 4.6 Controller (`mcu.kicad_sch`)
STM32C031K6T6, interne HSI. Toewijzing: PA0–PA7, PB0, PB1 = ADC (I, V_A, V_DA, V_B, NTC1–3, UV_DIV, VREF, VDS_fijn);
PA8 = GATE_CMD (TIM1_CH1, PDM); PA9/PA10/PA12 = USART1 TX/RX/DE; PB4 = HB (TIM3_CH1, capture); PB5 = FAULT;
PB6 = FAULT_CLR_N; PB7/PB8 = HB_OK/UVLO_OK; PB3/PA15 = LED's; SWD op J601 (1,27 mm, DNP).
- [V] Flashlayout en optiebytes (O-19), ADC-bemonstering versus de anti-aliasfilters.

## 5. Voorbereid op later (zonder implementatie)
| Toekomstige functie | Wat rev. A al heeft |
|---|---|
| CC/CV/CP/CR | U, I en T per cel gesynchroniseerd; de regeling gebeurt over cellen (bankselectie), niet lineair |
| Laagfrequente PDM | GATE_CMD op een timerkanaal; gate-energie per schakeling klein (2 × 178 nC); aan 1 µs / uit 0,16 µs; latch en UVLO blijven hardwarematig |
| Thermische load balancing | NTC per weerstand + optioneel bij de FET's; temperatuur en energie per cel in firmware |
| Synchrone stappen | heartbeat-capture (optie B) en broadcast-trigger (optie A) mogelijk zonder hardwarewijziging |

Schakelverliezen bij PDM en de thermische belasting van de FET's in PDM zijn nog niet doorgerekend [V].

## 6. Voorlopige PCB-plaatsing (historisch; vervangen door HW-007)
*(13-12)* Deze ruimtestudie is vervangen door de layout in HW-007. De generator `generate.py --pcb` blijft bestaan,
maar het gecommitte bord komt uit `layout_rev_a.py`, `copper_rev_a.py` en `route_rev_a.py`.

Automatische plaatsing (MaxRects-packer in `generate.py`) in zones die de domeinen scheiden: celvermogen bovenaan
(bussen, zekering, weerstandslippen), dan het SYS_GND-domein (daisy, RS-485, primaire LDO), de barrière (isolator,
DC/DC), het geïsoleerde domein (MCU, meten, beveiligen), de vermogenstrap en onderaan de tweede weerstandslippen.
Isolatiegrenzen staan op Cmts.User.
- [B] **Benodigd: 45 × 92 mm** met de kleine passieven aan de onderzijde (81 onder/67 boven). De 45 × 82 mm van een
  weerstandspaar is **~10 mm te kort**. Enkelzijdig past het niet: de courtyards samen zijn 2 746 mm², 74 % van 45 × 82.
- Grootste posten: banaanpad-plaatshouders (Ø 13,4 mm), IDC-headers (21,4 × 10 mm) en de mini-blade-zekeringhouder
  (16,6 × 7,3 mm). **Hefbomen**: bussen in het frame in plaats van op de PCB (ADR-0007 §2), een kleinere zekering of de
  zekering buiten de PCB (O-06), of een overhang die de 3D-scan toelaat.
- Niet gerouteerd; de vermogenskoper (RES_LO en PWR_B over de lengte, ~15 mm breed bij 2 oz) en de Kelvin-routing
  zijn handwerk. Dit is een ruimtestudie, geen layout.

## 7. Componenten
| Ref | Part | LCSC | Status | Bron |
|---|---|---|---|---|
| Q101, Q102 | Infineon IPT012N08N5 | C531199 | DS | Infineon datasheet rev. 2.4 (R_DS(on) 1,2 mΩ@10 V, 1,7 mΩ@6 V max; V_GS ±20 V; C_iss 13 nF; Q_gd 37 nC; R_G 1,6 Ω) |
| RS101 | Isabellenhütte BVS-M-R0005-1.0 | C466580 | DS | BVS datasheet issue 24-01-2025 (padlayout, 9 W @ 70 °C, 20 ± 50 ppm/K) |
| D101 | SMCJ26CA | C152084 | DS | BORN-datasheet (componentonderzoek 09-12) |
| U101 | TI UCC27511DBVR | C191027 | DS | SLUSAW9F (pinout, UVLO 4,2/max 4,65 V, R_OL, t_D2 ≤ 23 ns) |
| U201 | TI INA181A2IDBVR | C2058784 | DS | ina181.pdf (pinout DBV) |
| U202 / U203 | TI TLV9064IDR / TLV9062IDR (DNP) | C388176 / C398355 | DS | tlv9064.pdf (pinouts D-package) |
| U501 | TI TLV1704AIPWR | C181596 | DS | tlv1704.pdf (pinout PW = LM339, open collector, t_pHL 460 ns) |
| U502 | TI SN74LVC1G74DCUR | C70285 | DS | sn74lvc1g74.pdf (pinout) |
| U503 | Diodes 74LVC1G11W6-7 | C460526 | DS | DS35122 rev. 4-2 (pinout SOT26) |
| U301 | Chipanalog CA-IS3742LN | C5347249 | DS | datasheet v1.05 (2023-09-13): pinout, waarheidstabel default L |
| U302 | MaxLinear SP3485EN-L/TR | C8963 | DS | sp3485.pdf (pinout); JLCPCB basic |
| PS401 | YLPTEC B2412S-1WR3 | C5369469 | DS | datasheet A2.1 (2024-07-19): pinout 1 −Vin, 2 +Vin, 3 −Vo, 4 +Vo; min. last 10 %; ±15 %; C_load ≤ 560 µF |
| U401, U402 | TI TPS70933DBVR | C89347 | DS | tps709.pdf (pinout DBV, EN open = aan, C_out 2,2 µF) |
| U601 | ST STM32C031K6T6 | C5456169 | DS | KiCad-symbool + ST-datasheet (LCSC-kopie) |
| J301, J302 | XFCN BH254V-10P | C492442 | LISTING | 3 A per pin volgens catalogus [V] |
| D501 | BAT54S,215 | C47546 | LISTING | pinout uit de KiCad-bibliotheek [V] |
| overige | passieven, LED's, polyfuse, SMAJ15A, BZT52C15, JST-PH, ferriet | zie `bom/lc200_bom_full.csv` | LISTING | JLCPCB-API 12-12-2026 |
| J101/J102, J103–J106 | bus (M6-gat), weerstandsaansluiting 2,5 mm² *(13-12)*; F101 vervallen | — | OPEN / hand | O-21 |

Prijzen en voorraad zijn een momentopname. Laag op voorraad: STM32C031K6T6 (842), TLV1704AIPWR (401); genoeg voor
2 prototypes, nog niet voor een batch van 20 met marge.

## 8. Open punten en blockers voor rev. A
*(13-12)* De actuele lijst, gescheiden naar PCB-fabricage, assemblage en onder spanning brengen, staat in HW-007 §5.
De punten hieronder zijn de stand van 12-12. Punt 1 is vervangen door de meting van Vincent, punt 2 voor de zekering
vervallen en punt 3 vastgelegd (2,5 mm²).

1. **3D-scan** → contour, gaten, bus- en lippositie, en de beslissing over de printlengte (§6).
2. **O-21** banaanbus-part (≥ 32 A, kraag), **O-06/O-29** modulezekering: bepalen samen het grootste deel van de ruimte.
3. **HW-01** lipmaat en -positie → aansluiting van de weerstanden (J103–J106, nu 1,5 mm²-draadpads).
4. **O-35** FET-koeling via PCB-koper: pas te beoordelen met een routing; IR-meting op het prototype.
5. Geïsoleerde NTC-uitvoering (TS-SAFE-12), header-pinrating (O-15), zend-duty van de primaire LDO, minimale last bij
   de laagste rail (O-03), ladingpomp-hold en minimale heartbeatfrequentie.
6. Niet in rev. A: CHASSIS-aansluiting op de PCB (geen beugel zonder aangetoonde noodzaak, O-35).
