# HW-020 — Componentselectie hoofdcontroller (MCB), deel 1: kern (17-12-2026)

**Status: VOORSTEL (P).** Deel 2 (randschakelingen) staat in §5. Werkt de voorlopige keuzes uit van HW-019: een RS-485-segment per arm (O-67), een systeembus
(RS-485 #2), meetband 10 kHz gekalibreerd en 100 kHz als ontwerpdoel (O-65), plus de vier extra's. Vincent kan elk
daarvan omgooien. Voorraad: JLCPCB-API op 17-12-2026. **Voorraad verschuift dagelijks: opnieuw ophalen vlak vóór de
bestelling.** Aantal MCB's: 2 prototypes + 1 reserve (ASSUME, bestelbesluit Vincent).

## 1. Ontwerpregel: hergebruik van de LC200 RC2

Waar de MCB dezelfde functie heeft als de LC200, nemen we hetzelfde onderdeel. Dat zijn minder BOM-regels, een bekende
footprint en geen dubbel uitzoekwerk. Datasheetcontroles van de LC200-fase blijven geldig voor dezelfde toepassing.

| Functie | Onderdeel | LCSC | Voorraad | Herkomst |
|---|---|---|---|---|
| RS-485-transceiver (arm A, B, C, systeembus: 4×) | SP3485EN-L/TR | C8963 | 353 250 (basic) | LC200 U302 |
| 3V3-LDO (lokaal, kleine stroom) | TPS70933DBVR | C89347 | 110 427 | LC200 U402 (stroom van de MCB-voedingsboom eerst uitrekenen) |
| Geïsoleerde DC/DC (voeding van een geïsoleerde systeembusdriver, indien nodig) | B2412S-1WR3 | C5369469 | 4 275 | LC200 PS401 |
| Passieven 0603 (1 k, 10 k, 120 Ω, 390 Ω, 100 nF, …) | zoals LC200 | zie LC200-BOM | — | LC200 |

## 2. MCU: STM32G0B1CBT6 (voorstel)

| Eis (HW-017, HW-019) | STM32G0B1CBT6 (DS13560 Rev 6) |
|---|---|
| 3 RS-485-segmenten + systeembus + RD6006-link | **6 USARTs, alle met hardware Driver Enable** (tabel 9) + 2 LPUARTs |
| USB naar de PC (N-3) zonder extra brugchip | **USB 2.0 FS device, crystal-less** (voorpagina) |
| Heartbeats, STOP, interlockteruglezing, zoemer, ventilatortacho, trigger | **44 GPIO's** in LQFP-48 (tabel 2) |
| AUX-meting, temperatuur | 12-bit ADC, 0,4 µs, 14 + 3 kanalen (tabel 2) |
| Firmware en golfvormbuffer niet op de MCB (die zit op de meet-piggyback) | 128 KB flash, 144 KB SRAM (tabel 2) |
| Zelfde familie als de LC200 (STM32C031, Cortex-M0+) | Cortex-M0+, zelfde HAL, SWD en toolchain |
| Reserve | 2 FDCAN (een latere CAN-systeembus blijft mogelijk) |

- **LCSC C2847904, 1 178 op voorraad** (expand). Ruim genoeg voor 3 stuks, maar geen grote buffer.
- **SRAM (correctie vijfde review):** tabel 2 geeft 144 KiB zonder pariteit **of** 128 KiB met pariteit.
- **Familie (correctie vijfde review):** C0 en G0 delen de Cortex-M0+-kern, SWD en de Cube-werkwijze. Startup, device
  headers en HAL-configuratie zijn per serie verschillend (ST AN5969). Ervaring is overdraagbaar, code niet één-op-één.
- **Geen uitwisselbare terugval (vijfde review, CA-71).** Beide alternatieven zijn **herontwerpopties**:
  - STM32G070CBT6 (C529338, 15 793): maar 4 USARTs, die zijn met drie armen en de systeembus al op. Een USB-UART-brug
    heeft dan geen poort meer.
  - STM32G0B1KBT6 (LQFP-32, C5270165, 267 + TR 213): andere footprint; PB10/PB11/PB14 ontbreken, dus een eigen
    pinindeling.

### 2.1 Proefindeling USART-pinnen (vijfde review, CA-71)

Mijn eerste toewijzing (USART4 = systeembus) kon niet. Op de LQFP-48 hebben **USART2_DE (AF1) en USART4_RX (AF4) allebei
PA1** (pen 12) nodig. De andere USART4_RX-pinnen (PC11, PE9) zijn in dit pakket niet uitgevoerd. Een fysiek conflict.
De indeling van ChatGPT hieronder heb ik zelf nagelopen tegen DS13560 tabel 12 (pennen LQFP48) en tabellen 13, 15 en 16
(AF):

| Functie | USART | TX (pin / AF / pen) | RX | DE |
|---|---|---|---|---|
| Arm A | 1 | PB6 / 0 / 45 | PB7 / 0 / 46 | PB3 / 4 / 42 |
| Arm B | 2 | PA2 / 1 / 13 | PA3 / 1 / 14 | PA1 / 1 / 12 |
| Arm C | 3 | PB10 / 4 / 22 | PB11 / 4 / 23 | PB14 / 4 / 26 |
| Systeembus | 6 | PB8 / 8 / 47 | PB9 / 8 / 48 | PA7 / 3 / 18 |
| RD6006 (reserve) | 5 | PB0 / 8 / 19 | PB1 / 8 / 20 | — |

- Gereserveerd: PA11/PA12 USB, PA13/PA14 SWD, PF2 NRST. PB3 als DE1 voorkomt een conflict met USB_DP op PA12
  (PA12 = USART1_DE AF1).
- USART4 is in deze indeling geen volledige vrije poort. Indien later nodig: LPUART2 TX/RX op PC6/PC7 (AF3), nog na te
  lopen.
- **Proefindeling.** Vóór de layout nog controleren: ADC-kanalen, timers (heartbeat), resetniveaus van alle I/O (een
  heartbeat- of DE-pin mag tijdens reset niet hoog worden), DMA-toewijzing, overige I/O.
- Broadcasts gaan op drie poorten tegelijk uit. Het tijdverschil tussen de armen is pas aanvaardbaar na de meting van
  TS-MCB-21.

### 2.2 RD6006 en wat Vincent al heeft (HW-006)

- **RD6006:** de geraadpleegde handleiding zegt dat TTL in deze uitvoering nog niet beschikbaar is (bron: ChatGPT,
  vijfde review; niet zelf gecontroleerd). Voorstel (P): de RD6006 en de MCB voorlopig **elk apart via USB op de pc**;
  USART5 blijft gereserveerd. Het retourpad via USB/netaarde blijft O-60.
- **Al in huis (HW-006 §1):** drie grote GoodWe-spoelen; DC-link-, elektrolytische, film- en X/Y-condensatoren;
  stroomsensoren (type en geschiktheid onbekend); scheider GHX5-32P (niet gekwalificeerd voor de hoofdstroom); een
  gekochte fancontroller (type onbekend). Alles nog ongekarakteriseerd (M-DON-1…9).
- **SATA-splitter (gecorrigeerd, zesde ronde; conform HW-010 §2a):** binnen één kabelarm zijn de vijf uitgangen
  **juist parallel** verbonden: elke ader loopt naar alle uitgangen. Wat gescheiden moet zijn, zijn de **vijf
  adergroepen onderling**:

  | SATA-pinnen | Functie |
  |---|---|
  | 1–3 | RS485_A |
  | 4–6 | RS485_B |
  | 7–9 | AUX24 |
  | 10–12 | SYS_GND |
  | 13–15 | HEARTBEAT |

  Vooral de twee oorspronkelijke massagroepen (4–6 en 10–12) mogen nergens onderling verbonden zijn, niet in de kabel
  en niet in een stekker. Mijn eerdere zin haalde parallelle uitgangen en gescheiden groepen door elkaar.
  Het **geslacht van de ingang blijft VERIFY** tot fysieke controle.
- **Fancontroller:** uitgangspunt is een **zelfstandige commerciële temperatuurregeling** met eigen sensor. De MCB
  regelt niets; hij levert 24 V via een eigen zekering (TS-MCB-07) en heeft een **optionele tacho-ingang** (DNP-baar).
  Exact type VERIFY.

## 3. Nog te kiezen in deel 2
- **Voedingsboom:** 24 V → 5 V/3V3 (buck), stroombudget MCB + heartbeatbuffers + zoemer.
- **TVS op de 24 V-ingang:** V_RWM ≥ 26,4 V (bovengrens AUX, CA-50). De SMAJ15A van de LC200 zit daar achter een lagere
  spanning en is hier **niet** bruikbaar (stand-off 15 V).
- **Schakelbare zekering per module/arm:** high-side switch of eFuse met teruglezing (24 V, ~0,55 A per arm, HW-010 §2a).
- **Heartbeatbuffers en interlock-AND:** logica uit één familie, default laag (TS-MCB-01/02).
- **SATA-connectoren op de MCB:** het geslacht hangt af van de gekochte splitter (ingang mannelijk of vrouwelijk).
  **Controleren tegen de echte kabel** voordat de footprint vastligt.
- **STOP, trigger-BNC (geïsoleerd in het paneel), zoemer, tacho-ingang.**
- **Voorraad van alles opnieuw ophalen** en vastleggen als snapshot, zoals bij de LC200 (`bom_rc2.py`).

## 5. Deel 2: randschakelingen (17-12-2026, P)

Ontwerpregel (Vincent): per nieuwe BOM-regel staat erbij welke functie die oplevert en of bestaande hardware het al kan.
Rekenwerk: `tests/test_main_controller.py` (`test_mcb_3v3_budget_and_24v_input`,
`test_arm_switch_current_limit_stays_above_the_worst_arm`, `test_imon_divider_reads_the_arm_and_survives_the_fault_level`,
`test_heartbeat_output_worst_case_with_330_ohm`). Voorraad: JLCPCB-API 17-12-2026.

### 5.1 Voedingsboom: alleen 3V3

- **De MCB heeft geen 5 V nodig.** MCU, SP3485, logica en de heartbeat werken op 3V3. De meet-piggyback krijgt 24 V via
  de systeembuskabel en maakt zijn eigen geïsoleerde voeding. De zoemer en de fancontroller hangen aan 24 V.
- **Budget 3V3: 224 mA** (MCU 30 mA, 4 × SP3485 40 mA zendend, 4 biasnetwerken, 3 heartbeatarmen, LED's en logica;
  aannames gemarkeerd in de test). Uit 24 V bij 80 % rendement: ~39 mA.
- **Waarom geen LDO:** 20,7 V × 0,224 A = 4,6 W. Ook de TPS709 van de LC200 kan dit niet (150 mA).
- **Buck: LMR38010SDDAR** (C5219310, 7 546 op voorraad, ~$0,42). TI SNVSC73B:
  - 4,2–80 V in, 85 V abs. max., 1 A, synchroon (geen vangdiode), interne compensatie, VREF 1,0 V ±1 %;
  - variant S = PFM met spread spectrum, F = FPWM zonder; voor de MCB volstaat S;
  - HSOIC-8 met PowerPAD: met de hand te vervangen (repareerbaar), anders dan QFN-alternatieven.
- **Overwogen en afgewezen:** TPS560430/LMR51420 (36 V, te weinig marge boven de TVS), TPS54360B (3,5 A, externe
  compensatie en vangdiode: meer onderdelen), LMR36006 (QFN, weinig voorraad).

### 5.2 24 V-ingang: ompoling en overspanning

| Functie | Onderdeel | LCSC | Voorraad | Bron |
|---|---|---|---|---|
| Ompoolbeveiliging (P-FET in de plusleiding, gate via zener) | AO4485 | C51499 | 28 034 | AOS: V_DS −40 V, V_GS ±20 V, R_DS(on) < 15 mΩ bij −10 V |
| Gate-klem 10 V | BZT52C10 | C173431 | 118 233 | zener, generiek |
| Overspanning (na de FET) | SMBJ28A (Littelfuse, opdruk MG) | C178227 | 27 325 | V_RWM 28,0 V; V_BR 31,1–34,4 V bij 1 mA; V_C ≤ 45,4 V bij 13,3 A (10/1000 µs). Littelfuse SMBJ Series GK 11/30/26 v4 p. 2, via de zesde review; door mij niet zelf ingezien (403) |
| Ingangszekering | traag, ~3 A, houder of SMD | — | — | waarde na het 24 V-budget van de armen en de fan |

- **Waarom een P-FET en geen diode:** ~2,5 A totaal; een Schottky kost 1,25 W, de FET 94 mW (15 mΩ, V_GS −10 V, 25 °C)
  tot 144 mW (23 mΩ bij 125 °C).
- **Waarom de TVS ná de FET:** bij ompoling ziet alleen de FET de negatieve spanning (≤ 26,4 V < 40 V). Een
  unidirectionele TVS vóór de FET zou in doorlaat de voeding kortsluiten.
- **TVS (zesde review; Vincent 18-12: geen bestelblokkade, de 24 V-bron is nog niet gekozen):** de stand-off (28 V ≥ 26,4 V, CA-50) klopt. De 45,4 V is een
  datasheettestpunt, geen begrenzing per knooppunt: er blijft 2,6 V tot de 48 V (< 400 ms) van de TPS27S100, en
  achter een ingeschakelde arm ziet PS401 (21,6–26,4 V, 30 V/1 s, HW-010 §10) dezelfde piek; de zoemer-FET heeft 30 V.
  **Meten** met de gekozen 24 V/5 A-bron: inpluggen en lastafschakeling op de ingang, op de uitgeschakelde zoemer-FET en
  op PS401 achter een arm. De meting beslist of er extra bescherming nodig is.

### 5.3 Schakelbare zekering per uitgang: TPS27S100BPWPR

- **Onderdeel:** TPS27S100BPWPR (C2680365, 2 010 op voorraad, ~$1,17), HTSSOP-14. TI SLVSE42B:
  - 3,5–40 V, 48 V transiënt < 400 ms; 80 mΩ; EN 3,3 V-compatibel;
  - instelbare stroomgrens 0,5–6 A met R_ILIM = 1,233 V × 2000 / I; nauwkeurigheid ±20 % (warm), ±28 % (koud);
  - **variant B:** analoge stroommonitor IMON = I/500, ±5 % vanaf 0,1 A. Variant A heeft alleen een foutvlag.
- **Vier stuks:** arm A, arm B, arm C en de voeding van de meet-piggyback.
- **Wat het oplevert** (Self-Diagnosing, Repairable):
  - een arm met kortsluiting gaat alleen uit; de andere werken door (TS-MCB-01);
  - de power cycle van TS-MCB-04 kan per arm vanuit de MCB, zonder aan de kabels te komen;
  - stroom per arm terugmeten: een ontbrekende, extra of defecte module valt op (tegen de discovery);
  - een piggyback die hangt, kan opnieuw worden opgestart.
- **Kan het met bestaande hardware?** Een gewone zekering per arm geeft alleen de eerste functie, zonder terugmelding.
- **Instelling:** R_ILIM = 2,49 kΩ ±1 % → 0,706–1,281 A (koud, ±28 %). Statisch boven de 0,55 A van een volle arm; de
  nauwkeurigheid geldt volgens §6.5 voetnoot 3 alleen bij overbelasting > 1,5 × de instelling. Inschakelstroom van vijf
  modules, kortsluiting en herstel apart beproeven. **Vier hoge hoeken samen (5,1 A) passen niet in een 5 A-bron:**
  selectiviteit met ingangszekering en bron is open (A2-02).
- **Automatisch herstel (zesde review):** bij kortsluiting begrenst de TPS27S100 en herstelt met EN hoog vanzelf
  (SLVSE42B §7.3.2). De MCB ziet de fout aan IMON, zet **EN laag en houdt dat vast** tot een bewuste herstart. Gezonde
  armen blijven gevoed voor diagnose; tijdens een proef geldt HC-1 (TS-MCB-05: afbreken, alle heartbeats stoppen).
- **IMON naar de ADC (zesde review): deler 390 Ω + 680 Ω** naar SYS_GND, aftak op de 680 Ω. Beide waarden zitten al in
  de RC2-BOM (C23151, C23228), dus geen nieuwe regel. Met ±1 %:
  - hoogste lineaire waarde (VIMON 4 V) 2,561 V < laagste foutwaarde (4,3 V) 2,713 V; hoogste foutwaarde 3,137 V, onder
    de PFM-ondergrens van de 3V3 (−1,5 %, SNVSC73B §7.6), dus de ADC verzadigt niet;
  - 0,55 A → 0,748 V; 0,59 mA per ADC-stap.
  - De eerste deler (499/1k) liet alleen de hoogste fout tegen een nominale meting zien; dat was de verkeerde vergelijking.
- EN met pull-down: een MCU in reset laat alle uitgangen uit. DIAG_EN aan een GPIO.

### 5.4 Heartbeat-uitgangen en hardware-interlock

- **Logica: 2 × SN74LVC08ADR** (C468253, 53 820 op voorraad, ~$0,07), SOIC-14 (te vervangen met de bout). 8 AND-poorten,
  één BOM-regel:

  | Poort | Ingangen | Uitgang |
  |---|---|---|
  | 1 | IMD_OK · LEK_OK | ILK1 |
  | 2 | ILK1 · MSP_OK (reserve; normaal geplaatste jumper naar 3V3 zolang er geen MSP is, D-01) | ILK2 |
  | 3 | ILK2 · LOOP_OK | **ILK_OK** (teruglezing naar de MCU) |
  | 4–6 | **RUN** (flipflop, §5.9) · HB_x van de MCU-timer | HEARTBEAT_A/B/C via R_out |
  | 7 | ILK_OK · PG (LMR38010) | CLR̅ van de flipflop |
  | 8 | reserve, ingangen naar SYS_GND | — |

- **Default laag:** elke ingang heeft een pull-down (100 kΩ). Wat er niet is, schakelt uit. SN74LVC08A: VIH 2 V,
  ingangen tot 5,5 V.
- **Waarom een statisch hoog niets doet:** de LC200 heeft een ladingspomp op HEARTBEAT; alleen een toggelend signaal
  geeft HB_OK. Een AND-uitgang die vastzit (hoog of laag) schakelt dus uit.
- **R_out en LOOP_OK: vervangen door §5.9** (zesde review en AUDIT-002). De oude tekst (330 Ω, DNP-jumper in serie,
  R_out als zekering) geldt niet meer.

### 5.5 STOP, zoemer, tacho, trigger

| Functie | Uitvoering | Nieuwe BOM-regel? | Prioriteit |
|---|---|---|---|
| STOP | gekochte paddenstoelknop met mechanische vergrendeling, verbreekcontact in LOOP_OK; tweede contact (indien aanwezig) naar een GPIO | alleen connector | nu |
| Zoemer | gekochte 24 V-paneelzoemer via een low-side FET **AO3400A** (C20917, **basic**, 1,35 M) met vrijloopdiode | nee (basic) | voorstel |
| Fan-tacho | optioneel: connector, 10 kΩ pull-up naar 3V3, serieweerstand naar een timer-ingang; DNP-baar | nee | reserveren |
| Fan-voeding | 24 V via een eigen zekering, de commerciële regeling regelt zelf | nee | nu |
| BNC-trigger | voorbereid, DNP: kanaal van een **CA-IS3742LN** (LC200), geïsoleerde zijde gevoed door **B2412S** + **TPS70933** (LC200), 50 Ω serie naar een geïsoleerd gemonteerde paneel-BNC (O-66) | nee (hergebruik) | voorbereiden |

- AO3400A (AOS): V_DS 30 V, V_GS(th) max 1,45 V, R_DS(on) < 48 mΩ bij 2,5 V. Geschikt voor 3V3-sturing. De
  vrijloopdiode houdt V_DS onder 30 V bij 26,4 V AUX.
- Bankspanningsindicatie en NTC's op de verbindingen horen bij de vermogensprint/piggyback A (ander massadomein),
  niet bij de MCB.

### 5.6 USB en overige

- **USB-C:** TYPE-C-31-M-12 (C165948, 167 881) + ESD **USBLC6-2SC6** (C2687116, 116 575) + 2 × 5,1 kΩ CC. Zonder
  kristal: HSI48 met CRS levert de USB-klok (DS13560). USB-massa = SYS_GND = pc-aarde: zie O-60 en HW-017 §3.
- **SWD:** 2 × 5 1,27 mm-header zoals op de LC200.

### 5.7 Nieuwe BOM-regels tegenover deel 1

| Regel | Waarom nodig | Bestaand alternatief? |
|---|---|---|
| LMR38010SDDAR + spoel | 3V3 uit 24 V zonder 4,6 W warmte | nee |
| AO4485 + BZT52C10 | ompoolbeveiliging (TS-MCB-07) | nee |
| SMBJ28A | overspanning 24 V (VERIFY) | SMAJ15A/SMCJ26CA van de LC200 te laag |
| TPS27S100BPWPR | zekering + schakelen + stroom per uitgang | gewone zekering: alleen de eerste functie |
| SN74LVC08ADR | interlock en heartbeat-AND (TS-MCB-02) | nee |
| SN74LVC1G74DCUR | stopgeheugen (A2-01) | nee |
| SN74LVC2G17DBVR | Schmitt-ingang LOOP_OK, tweede kanaal reserve | nee |
| TYPE-C + USBLC6 | USB naar de pc (N-3) | nee |
| AO3400A | zoemer | basic part, geen opslag |

Hergebruik zonder nieuwe regel: SP3485 (4×), CA-IS3742LN, B2412S, TPS70933, 0603-passieven.

### 5.8 Open punten deel 2

- AUX-pieken meten per knooppunt (TVS, PS401, zoemer-FET), zie §5.2.
- Pinrating van de SATA-connector en het geslacht van de splitteringang (VERIFY, fysiek).
- Spoel en condensatoren van de LMR38010 kiezen volgens SNVSC73B §9 (frequentie, L, C_OUT).
- 24 V-budget van fan en piggyback (typen VERIFY) → ingangszekering.
- Resetniveaus van alle EN-, DE- en heartbeatpinnen vóór de layout (§2.1).

### 5.9 Stopgeheugen, LOOP_OK en heartbeatmarge (zesde review, AUDIT-002 A2-01; P)

**Het probleem (gereproduceerd):** een AND onthoudt niets. Komt ILK_OK terug terwijl de MCU-timer nog pulst, dan
passeren de flanken meteen, ook als `heartbeat_restore_allowed` nog False is. Een LC200 die een oud GATE_CMD bewaart,
schakelt dan weer in.

**Oplossing in hardware: een flipflop na de AND.**

| Onderdeel | LCSC | Voorraad | Bron |
|---|---|---|---|
| SN74LVC1G74DCUR (D-flipflop met PRE̅/CLR̅) | C70285 | 21 965 | TI, functietabel 8-1: CLR̅ laag → Q laag, asynchroon |
| SN74LVC2G17DBVR (2 × Schmitt-buffer) | C10429 | 71 706 | TI: VT+ ≤ 2,0 V, VT− ≥ 0,8 V, hysterese ≥ 0,4 V bij 3 V |

- D en PRE̅ aan 3V3. **CLR̅ = ILK_OK · PG** (poort 7; PG van de LMR38010 houdt CLR̅ laag tot de 3V3 in regeling is).
- **Q = RUN** gaat naar poorten 4–6 en terug naar de MCU. CLK = GPIO **ARM** met pull-down.
- Gedrag: elke onderbreking van ILK_OK, hoe kort ook, wist Q. Komen de contacten terug, dan blijft Q laag. Alleen een
  bewuste ARM-flank, ná TS-MCB-04 en met CLR̅ hoog, zet Q weer. Met CLR̅ laag doet een klokflank niets.
- Opstarten en reset: PG laag → Q laag; de CLK-pin is tijdens reset analoog met pull-down, dus geen spookflank.
- Een stoorpuls op ILK_OK geeft een onnodige stop, nooit een onbedoelde start (faalrichting veilig).
- **Tweede laag zonder BOM (P, van ChatGPT):** ILK_OK ook op **PC13 = TIM1_BKIN** (AF2), heartbeats op **PA8/PA9/PA10
  = TIM1_CH1/2/3** (AF2; nagelopen in DS13560 tabellen 13 en 17). Een break wist MOE asynchroon; met AOE = 0 geeft
  alleen software weer vrij. De firmware geeft per geldige bewakingsronde alleen de bijbehorende pulsen
  (herhalingsteller), zodat een vrijlopende timer geen vastgelopen taak maskeert (TS-MCB-03).

**LOOP_OK (zesde review: hoe test je een seriekring?)**

```
3V3 ─ 1 kΩ ─ [STOP, verbreek] ─ T1 ─ [hulpcontact scheider] ─ T2 ─ [testjumper, normaal geplaatst] ─ LOOP_RAW
                                  │                               │                                     │
                               10 kΩ → GPIO                   10 kΩ → GPIO                     10 kΩ naar SYS_GND
                                                                                                        │
                                                                                     SN74LVC2G17 → LOOP_OK
```

- Gesloten: LOOP_RAW = 3,3 × 10/11 = 3,0 V > VT+ (2,0 V). Open: 0 V < VT− (0,8 V). De Schmitt-ingang lost de trage
  flank op (100 kΩ en alleen al 5 pF ingangscapaciteit gaven ~458 ns van 2,0 naar 0,8 V, terwijl de LVC08 8 ns/V wil).
- **De testjumper is normaal geplaatst.** Een DNP-jumper in serie zou de lus altijd open laten. Eruit halen = testen.
- **Teruglezing per knooppunt (T1, T2, LOOP_RAW):** de MCU leest welk contact open is, maar stuurt nooit tegen de lus.
- **Forceren (voorstel P, wijziging TS-MCB-02):** STOP en hulpcontact zijn mechanisch en worden **per sessie fysiek
  bediend** (STOP indrukken, scheider openen), met controle van alle drie de heartbeatuitgangen. IMD_OK en LEK_OK forceert
  de meetmodule op commando; MSP_OK wordt een normaal geplaatste jumper in plaats van een vaste 0 Ω.

**Heartbeatmarge (zesde review): R_out = 150 Ω.**
- De 2,36 V bij 330 Ω rustte op een aangenomen VOH van 3,0 V. Gegarandeerd is VOH ≥ 2,4 V bij VCC 3 V en −12 mA tot
  85 °C (SN74LVC08A §5.7); onze last is ~1,3 mA, dus dat is een veilige ondergrens.
- Nodig aan de buffer bij 2,0 V op de verste isolator, met R305 +1 %, R306 −1 % en R_out +1 %: **2,541 V bij 330 Ω**
  (geen garantie) en **2,357 V bij 150 Ω**. Kortsluiting naar SYS_GND: 22 mA < 24 mA. De kabels zijn ~30 cm in één
  kast (Vincent 18-12): de massaval is verwaarloosbaar. Controle op het prototype, geen bestelblokkade.
- **Geen veiligheidskrediet meer voor "R_out brandt door":** een dubbele fout naar 26,4 V geeft ver boven de ±50 mA
  absolute grens van de LVC. Gevolg: buffer kapot (SOIC, vervangbaar), de heartbeat staat stil (veilige richting). De
  terugleesweerstand van 10 kΩ naar een FT-pin beschermt de MCU dan niet (FT: positieve injectie niet toegestaan,
  DS13560); dit is een dubbele fout, benoemd als restrisico.

## 4. Bronnen
- STMicroelectronics, DS13560 Rev 6, STM32G0B1xB/xC/xE datasheet: voorpagina, tabel 2 (features), tabel 9 (USART),
  tabel 12 (pennen), tabellen 13/15/16 (alternatieve functies).
- ST AN5969, migratie tussen STM32G0 en STM32C0.
- TI SNVSC73B (LMR38010), SLVSE42B (TPS27S100), SN74LVC08A-datasheet; AOS AO4485 en AO3400A (17-12-2026).
- JLCPCB-componentdatabase, opgevraagd 17-12-2026 (voorraad en LCSC-nummers hierboven).
