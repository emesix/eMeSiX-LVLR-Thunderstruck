# HANDOVER — Hoofdcontroller Thunderstruck (16-12-2026)

Overdracht voor de volgende ontwikkelfase: de **hoofdcontroller**, de centrale besturing in het dock (ADR-0007: "10 ×
LC200 + CH11 + controller + dock"). Dit document **neemt geen nieuwe besluiten**. Het verzamelt wat al vastligt
(ADR's, requirements, HW-documenten, rekenmodellen) en wat nog open is. Er is nog niets ontworpen:
`firmware/controller/` bevat alleen een README. Er is geen schema en geen componentkeuze.

**Randvoorwaarde:** LC200 RC2 is bevroren (`HANDOVER.md`, HW-016). De hoofdcontroller past zich aan de LC200 aan,
niet andersom. Systeemkabel, heartbeat, RS-485-fysiek en AUX-spanning liggen vast in de LC200-hardware.

**Vervolg (16-12):** architectuurvoorstel in `docs/hardware/HW-017-hoofdcontroller-systeemarchitectuur.md`,
systeem-FMEA in `docs/safety/SFMEA-001.md`.

Statuslabels: **U** = gebruikersbesluit (Vincent), **P** = voorstel (nog niet besloten), **O** = open,
**VERIFY / ASSUME** zoals in `params.py`.

---

## 1. Taken van de hoofdcontroller (volgt uit bestaande besluiten)

| # | Taak | Bron | St |
|---|---|---|---|
| T-1 | **RS-485-master** op `SYS_GND` | ADR-0003, ADR-0001 | U |
| T-2 | **Discovery** van modules op STM32-UID (`SEARCH`/`ASSIGN`/`PING`), met afhandeling van botsingen en een nonce; daarna dezelfde tak opnieuw doorzoeken | ADR-0008, TS-ADDR-01/02 | U |
| T-3 | **Registry en instrumenthistorie:** logische positie `CHnn` ↔ serienummer `LC200-NNNNNN`; vervanging en verplaatsing loggen | ADR-0008, TS-ID-07 | U |
| T-4 | **Plausibiliteit vóór het armen:** `DUPLICATE_SERIAL`, `ADDRESS_CONFLICT`, `UID_MISMATCH`, `UNKNOWN_SERIAL`, `MISSING <pos>`, `UNPLACED` → armen geweigerd | ADR-0008, TS-ID-08 | U |
| T-5 | **Heartbeat genereren in de hoofdlus van de software**, niet met een vrijlopende hardwaretimer. Een vastgelopen controller stopt dan de heartbeat | TS-PROT-07, TS-PROT-11 | U |
| T-5a | **HC-1, besluit Vincent 16-12:** individuele modules worden **via RS-485** bestuurd en uitgeschakeld. Bij verlies van communicatie met een module die deelneemt aan de actieve test: **de actieve test afbreken en beide gedeelde heartbeatlijnen stoppen** (beide kabelarmen). Geen wijziging aan LC200 RC2 | TS-PROT-11 (herzien) | U |
| T-6 | **Synchronisatie:** broadcast-sampletrigger (optie A) plus tijdstempels met offset- en driftcorrectie (optie C). Geen SYNC-ader | ADR-0003 (besluit 13-12), HW-010 §2a | U |
| T-7 | **Laststappen deterministisch op de trigger**, niet op het moment dat een bericht binnenkomt | TS-PROT-10 | U |
| T-8 | **Topologieverificatie vóór het armen:** 22 maskers (all-off, all-on, 10 × single-on, 10 × single-open) met de RD6006 (5 V / 3 A) en een tolerantievenster. Single-open is verplicht | ADR-0005, ADR-0010, TS-VER-01…05 | U |
| T-9 | **Vermogensbedrijf pas na een geslaagde verificatie** | TS-VER-05, TS-DIAG-TOPO-07 | U |
| T-10 | **LOAD/BYPASS-precheck:** gekalibreerde R en gemeten bronspanning; weigeren bij een all-bypass keten, een ontbrekende brug, een verkeerde patchkabel of een onverwachte serie-/parallelmatrix | HW-013 §4, §5, §8 | U |
| T-11 | **Arm-check bronspanning:** DC \|V_gem\| ≤ 16 V, AC-RMS ≤ 16 V, piek \|v\| ≤ 22,6 V, apart beoordeeld (meting door CH11) | TS-SAFE-10 | U |
| T-12 | **Toelating bron × topologie:** de bronklasse staat in het testprofiel. 10P1S + auto-accu geweigerd; 10P1S + HiCap OPEN | TS-SAFE-11, O-33 | U |
| T-13 | **Isolatiebewaking als voorwaarde:** isolatie van beide polen boven de drempel vóór het armen; bij een fout de interlock, de latch en de melding "ISOLATION FAULT – operate main disconnect switch" | TS-SAFE-02…04, -09 | U |
| T-14 | **Topologieafhankelijke balanscontrole:** KCL per serietak, KVL per parallelgroep, klem ↔ CH11, Σ P. **Niet** Σ I_cel = I_CH11 | TS-MEAS-05 | U |
| T-15 | **Thermisch management:** derating en inhibit op temperatuur én pulsenergie; melding "Toedeledoekie! Wacht maar lekker met je test." | TS-THERM-06/07 | U |
| T-16 | **Dutygrens:** bij 16 V op de laagste weerstand (0,57 Ω) maximaal 44,5 %. Wordt **alleen door de firmware** bewaakt | ADR-0009 #2, HW-013 §4b | U |
| T-17 | **Modusregistratie** RAW / FILTER / CAPACITIVE / INDUCTIVE in het testprofiel; de balanscontrole kent de C·dV/dt-term | ADR-0014, TS-RLC-01/02, O-50 | P |
| T-18 | **UI** (WebUI genoemd in de controller-README): patchconfiguratie kiezen of tekenen, meldingen ("TOEDELOEDOEKIE !!!" bij een afwijkende topologie) | ADR-0005 #1, `firmware/controller/README.md` | U (inhoud), O (platform) |
| T-19 | **Fault-reset:** een vergrendelde fout in een LC200 wordt alleen gereset met een expliciet commando of een power cycle | ADR-0004 #1 | U |

---

## 2. Interfaces naar de LC200 (vast in RC2)

### 2.1 Systeemkabel
- **Kabel:** SATA-voedingssplitter, 18 AWG, 5 aders. Twee armen van 1-in-5 met de hoofdcontroller in het midden
  bedienen 10 modules. Per arm ~0,55 A worst case (HW-010 §2a).
- **Connector op de LC200:** J303, Hanbo SATA-019M-15PS1BY (male, apparaatzijde, THT). Steekt 2,80 mm over de korte
  rand van de controller (HW-016 §10).

| SATA-pinnen | PC-functie | LC200-net |
|---|---|---|
| 1–3 | 3,3 V | RS485_A |
| 4–6 | GND | RS485_B |
| 7–9 | 5 V | AUX24 |
| 10–12 | GND | SYS_GND |
| 13–15 | 12 V | HEARTBEAT (buitenste ader, alleen naast SYS_GND) |

- **Orderstop LC200:** de pinoriëntatie van J303 (P1 aan de sleutelkant) wordt aan een echt exemplaar bevestigd
  (HW-016 §9). Pas daarna is deze tabel fysiek geborgd.
- **Verkeerd aansluiten:**
  - een pc-voeding op een LC200 geeft niet-gespecificeerd gedrag;
  - een Thunderstruck-kabel in een pc-schijf geeft schade.

  Maatregel: label "24 V – niet voor pc", en geen pc-voeding in de behuizing (HW-010 §2a, B-8).
- **Kabelcontrole vóór gebruik:**
  - doorgangstest op 5 aparte aders;
  - de massagroepen 4–6 en 10–12 zijn nergens onderling verbonden.

### 2.2 AUX24
- **Systeemvoeding:** één gestabiliseerde 24 V DC-voeding, 5 A / 120 W, voor het hele systeem: LC200's, de
  toekomstige MSP, de ventilatoren en de centrale besturing.
  - Instelling: **24,0 V ± 0,5 V**, gemeten.
  - Het ingangsbereik van PS401 is 21,6–26,4 V (HW-010 §10).
- **Begroting (worst case):** 10 × LC200 = 25,8 W (`test_system_aux_budget…`).
  - Reserveringen (ASSUME): MSP 10 W, **centrale besturing 15 W**, ventilatoren 10 W.
  - Totaal 60,8 W.
  - Een echt ontwerp van de hoofdcontroller vervangt de reservering van 15 W.
- **Geen PE:** de AUX-voeding is klasse II of extern. Niets verbindt CHASSIS met PE (TS-SAFE-12).

### 2.3 HEARTBEAT
- **Eén gedeelde ader per kabelarm, dus twee heartbeatlijnen vanuit de hoofdcontroller.** Bij communicatieverlies
  stoppen beide (HC-1, T-5a).
- **Belasting:** per module R306 = 10 kΩ naar SYS_GND. Per arm van 5 modules is dat 2 kΩ (1,65 mA bij 3,3 V); voor
  beide armen samen 1 kΩ, 3,3 mA (HW-010 §2a).
- **Pad in de module:** de ader loopt via de isolator CA-IS3742 en R523 (1 kΩ) naar een ladingspomp (C505) met een
  hold-knoop (100 kΩ ∥ 100 nF). HB_OK valt af als de hold-knoop onder VREF zakt.
- **Frequentie: maximaal 1 kHz** (REQ, `tests/test_rc2_dfr.py` `F_HB_MAX`, R523).
- **Timeout:** 1,9–6,0 ms na de laatste flank, bij een hold-spanning van 2,0–3,0 V (ASSUME;
  `test_lc200_rev_a.py`, `heartbeat_timeout`).
  - De **minimale** heartbeatfrequentie is VERIFY op het prototype (HW-002 §4.3).
  - De periode moet in elk geval korter zijn dan de kortste timeout.
- **Kwalificatieproef op de LC200** (HW-010 §7):
  - bron los, met maximaal RS-485-verkeer: HB_OK valt af;
  - HEARTBEAT kortgesloten naar A en naar B: HB_OK valt af.
- **Spanningsniveau:** 3,3 V-logica aan de SYS-kant. De isolator werkt op 3V3_SYS van de module. Het exacte niveau en
  de drijfsterkte van de bron in de hoofdcontroller zijn nog niet ontworpen (O, §5).

### 2.4 RS-485
- **Per module:** SP3485 aan de SYS-kant, met isolator CA-IS3742LN (4 kanalen: TX, DE, RX, HB; default low, dus DE
  laag bij een dode ingangszijde).
- **Terminatie:** 120 Ω via soldeerbrug JP301, alleen aan de twee verre uiteinden en **niet op de hoofdcontroller**
  (HW-010 §2a, ADR-0007 §7).
- **Failsafe-bias:** 2 × 390 Ω via JP302/JP303 (236 mV in rust met 2 × 120 Ω terminatie, RA-001 R6), op **precies één
  node**. Welke node dat is (een module of de hoofdcontroller), staat nog niet vast (O, §5).
- **Ontvanger in de module:** RE̅ en DE gescheiden, met pull-up op RO (RA-001 R8). Tijdens het zenden van de module
  is RO hoogohmig.
- **Thermiek in de module:** de primaire LDO van de module wordt warm bij continu zenden. Met 4 × 100 Ω is dat ≈ 40 K
  (O-38, O-42). **De zend-duty van de modules moet laag blijven**, en dat is een eis aan het protocol.
- **Niet vastgelegd:** baudrate, frameformaat en registermap.
  - ADR-0003 noemt "het registeroverzicht (`sample_timestamp` in µs) zoals in de brief". De brief staat niet in de
    repo.
- **Optioneel:** een firmware-update van de modules over RS-485 via de systeembootloader van de STM32C031 (PA9/PA10;
  VERIFY AN2606, HW-010 §5).

### 2.5 Gedrag van een LC200 dat de hoofdcontroller ziet

| Wat | Gedrag | Bron |
|---|---|---|
| Bootcontrole | `NOT_PROVISIONED`, `MFG_CORRUPT`, `UID_MISMATCH`, `CAL_CORRUPT`, `NOT_CALIBRATED`, `CAL_SERIAL_MISMATCH` → de module blijft uit | ADR-0008 |
| Status-LED | uit / groen ready / blauw active / geel derating / rood fault latched (hardware) / knipperend blauw identify | ADR-0008, TS-ADDR-03 |
| Lokale trip | ±49,0…53,8 A over alle tolerantiehoeken, vergrendeld | TS-PROT-01 |
| Heartbeat weg, UVLO, trip | in LOAD gaat de module uit; **in BYPASS wordt de weerstand ingevoegd, de kring loopt door.** Volledig afschakelen is een centrale taak | HW-013 §4 |
| Zonder of met defecte controllerprint | gate uit, of de trip blijft werken (de vermogensprint is autonoom veilig) | ADR-0015 #1, `test_rc2_dfr.py` |
| Meetbereik stroom | 12-bit ADC, 32,2 mA/LSB, nominaal ±62 A; auto-zero zodra de FET's uit zijn | TS-MEAS-03/09 |
| Spanning | bipolair, ±30 V, 16,6 mV/LSB (grof V_DS-pad) | HW-002 §4.2, TS-DIAG-02 |

### 2.6 Vermogenspad (niet door de hoofdcontroller geschakeld)
- **Aansluitingen:** drie 4 mm-aansluitingen per module op M6-torens: A = PWR_A, B = PWR_B, L = RES_LO (ADR-0007 §2).
- **LOAD/BYPASS** is statisch: spanningsloos gekozen met een 4 mm-dubbelstekker op A–B. Er is **geen** automatische
  topologieschakeling.
- **Stroomgrens per module en ketenstroom in BYPASS:** ≤ 28,0 A DC / 39,6 A piek (ADR-0007 §3, HW-013).
- **De gezamenlijke hoofdstroom loopt nooit via 4 mm**, maar via busbars.

---

## 3. Centrale onderdelen die bij de hoofdcontroller horen (grotendeels voorstel)

| Onderdeel | Stand | Bron |
|---|---|---|
| Hoofdzekering | **U:** centraal, geen modulezekeringen. Afschakelvermogen ≥ 7,3 kA DC (accu), **≥ 9,6 kA zolang de HiCap-ESR niet gemeten is**. Bewijs via fabrikantgegevens | ADR-0004 #4/#5, TS-PROT-08, O-06, O-32 |
| Handmatige DC-scheider | **U:** vereist, voor DC gekwalificeerd. Onder last of stroomloos: zie C-09 | TS-SAFE-06, O-25, O-45 |
| Isolatiebewaking (IMD) met schakelbare brug en zelftest | **U:** veiligheidsfunctie (CHASSIS zwevend, O-24) | TS-SAFE-01…04, -09, ADR-0012 |
| Gemeenschappelijke hardware-interlock | **U:** vereist (TS-SAFE-04). **P:** invulling als AND van actief-hoge ok-signalen, die ook de HEARTBEAT gate | TS-SAFE-04, ADR-0011 #4, TS-MSP-04 |
| CH11 (±400 A, eigen domein, ook de 3 A van de topologietest oplossen) | **O:** apart of in de MSP-retourtrap | ADR-0006, TS-SYS-03, TS-VER-07, O-31, D-09 |
| MSP (tweepolige elektronische hoofdschakelaar) | **P** (D-01 open) | ADR-0011, HW-003, TS-MSP-* |
| Precharge-/diagnosepad, ontlaadpad | **P** | ADR-0013, TS-PRE-* |
| RCM (fluxgate) | **P:** optioneel; alleen de kerndoorvoer reserveren | ADR-0012, TS-RCM-* |
| RLC-aansluitpunt | **P:** alleen een klem, geen componenten | ADR-0014, D-13 |
| Ventilator in de behuizing | **U:** geforceerde lucht, geen eigen ADR | ADR-0015 (besluit 13-12) |

---

## 4. Rekenmodellen (bestaand, met tests)

Alle modellen staan in `src/thunderstruck/`, de tests in `tests/`. Modelbewijs is geen hardwarebewijs.

| Model | Inhoud | Relevant voor |
|---|---|---|
| `topology.py` | patchpaneel, SP-structuren, maskers, afhankelijkheidsmatrix, balansregels | T-8, T-14 |
| `verification.py` | actieve topologieverificatie onder niet-ideale hardware (Monte Carlo, tolerantievenster) | T-8, T-9 |
| `discovery.py` | RS-485-discovery op UID, botsingen, nonce | T-2 |
| `identity.py` | manufacturing- en kalibratierecords (bytelayout, CRC32), register, bootcontrole | T-3, T-4 |
| `protection.py` | kortsluitstroom, latency → piekstroom, clampenergie, afschakelvermogen | §3 zekering |
| `safety.py` | SFA van frame-isolatiefouten, oriëntatieregel, bron × topologie | T-12, T-13 |
| `modules.py` | bankconfiguraties nPmS, AUX-daisy (24 V) | §2.2 |
| `branch_currents.py` | stromen per cel, weerstand en geleider voor elke nPmS en elk masker | T-10, T-14 |
| `thermal.py` | transiënt thermisch budget van een startpuls | T-15 |
| `uncertainty.py` | onzekerheidsbudget stroommeting | T-14 |
| `sense.py`, `power.py`, `lc200_rev_a.py` | meetketen, verliezen, heartbeat-timeout, trip-hoeken | §2.3, §2.5 |
| `switch_platform.py` | belastingsprofiel en limieten van de schakelaar (duty, contactstroom) | T-16 |
| `msp.py`, `precharge.py`, `residual.py`, `isolation_switch.py`, `rlc_modes.py` | centrale keten (voorstel) | §3 |
| `hardware/lc200/kicad/tools/config_modes.py` | LOAD/BYPASS per brugpositie, `precheck_current_bound` | T-10 |

---

## 5. Open beslissingen

**Uit de architectuursynchronisatie** (SYNC-001 §5). Allemaal nog open, bewust voor de nieuwe ontwikkelfase (Vincent 16-12):
- **D-01** MSP ja / nee / alleen footprint;
- **D-02** plaats in de keten;
- **D-03** FET-type;
- **D-04** tripdrempel;
- **D-05** RCM;
- **D-06** isolatieschakelaar en hulpcontact;
- **D-07** precharge-weerstand;
- **D-08** grenzen van de meetbrug;
- **D-09** CH11 in de MSP of apart;
- **D-10** massanetten `ISO_GND_21/22/11`;
- **D-13** RLC-klem;
- **D-14** budget;
- **D-15** accu in 10P1S na de MSP-kwalificatie.

D-11 (RSP = LC200) en D-12 (HDA-002-correcties) zijn in de praktijk ingehaald door LC200 RC2, maar staan niet
formeel als besloten genoteerd.

**Overige open punten:**

| # | Onderwerp | Waarom het voor de hoofdcontroller telt |
|---|---|---|
| HC-1 | ~~Gedeelde HEARTBEAT tegenover TS-PROT-11~~ **Besloten 16-12 (Vincent):** individuele modulebesturing via RS-485; bij communicatieverlies de actieve test afbreken en beide gedeelde heartbeatlijnen stoppen. TS-PROT-11 is herzien | gesloten; uitwerking in het protocol (HC-2) en de heartbeatbron (HC-3) |
| HC-2 | Protocol: baudrate, frames, registermap, zend-duty van de modules (LDO-warmte, O-38/O-42) | firmware van beide kanten |
| HC-3 | Plaats van de failsafe-bias (JP302/JP303 op één node) en de bron van de heartbeat (niveau, drijfvermogen voor 2 × 5 × 10 kΩ, beveiliging tegen kortsluiting naar A/B) | hoofdcontrollerhardware |
| HC-4 | Skew van de synchronisatie meten op 2 prototypes | O-04 |
| HC-5 | CH11: bereik ±400 A **en** 3 A met σ ≈ 40 mA | O-31, TS-VER-07 |
| HC-6 | HiCap in 10P1S na een vastgelopen FET: route (a) pulsenergie of (b) "alle gezonde cellen aan" | O-33 |
| HC-7 | Modusbewuste balanscontrole | O-50 |
| HC-8 | Flashlayout en bootloader van de LC200 (gereserveerde pagina's) | O-19 |
| HC-9 | Topologie-identificatie zonder hypothese (n = 10, meervoudige fouten); geen V0.1-eis | O-05 |
| HC-10 | UI-platform. De GoodWe-donor bevat een HF-LPB100 WiFi-UART (`docs/verification/capabilities.md`); dat is beschikbaar, maar niet gekozen | T-18 |
| HC-11 | Budget ≤ €500 opnieuw beoordelen met MSP, isolatieschakelaar en IMD | C-03, D-14, O-52 |

---

## 6. Ontwerpbeperkingen

- **Scope:**
  - hobby- en laboratoriuminstrument;
  - 0–16 V DC (beide polariteiten) en 0–16 V RMS AC;
  - **geen mains** (de 230 V-variant is apart);
  - budget compleet instrument **≤ €500**;
  - geen IEC 61010-certificering (wel als ontwerpreferentie) (`docs/scope.md`).
- **Ontwerpregel:** een nieuwe feature eerst met bestaande hardware. Een BOM-uitbreiding vraagt een aantoonbare
  functionele noodzaak. Software op aanwezige hardware mag, mits de hardware geschikt is (TS-CAP-01).
- **De toestand is veilig vóór menselijke interventie.** De scheider is voor herstel, niet voor de veiligheid
  (TS-SAFE-05).
- **Massanetten:**
  - nooit een generiek GND;
  - `SYS_GND`, `ISO_GND_xx`, …, `CHASSIS` (ADR-0002);
  - geïsoleerde domeinen van verschillende cellen worden nooit verbonden;
  - nieuwe centrale domeinen volgens D-10.
- **CHASSIS zwevend en bewaakt.** Elk metaal in thermisch contact met een weerstand of FET hoort bij CHASSIS
  (TS-SAFE-12).
- **SWD van een LC200 alleen via een USB-isolator**: de MCU ligt op celpotentiaal (HW-010 §5).
- **Bewijsvoering:** fabrikantgegevens waar mogelijk, berekening waar verantwoord, fysieke beproeving waar nodig. Geen
  kA-beproeving (`docs/verification/capabilities.md`).
- **Ontwerpvolgorde (CLAUDE.md):**
  1. ADR;
  2. requirements;
  3. rekenmodule en tests;
  4. componentselectie;
  5. schema;
  6. review;
  7. layout;
  8. 2 prototypes;
  9. kwalificatie;
  10. batch.

  Geen bestelling of merge zonder Vincent.
- **LC200 RC2 bevroren:**
  - SATA-pinout, gedeelde heartbeatader, 24 V AUX, RS-485 met terminatie aan de uiteinden en de LED-semantiek liggen
    vast;
  - de B2B-interface (19 netten) is intern in de module en niet zichtbaar voor de hoofdcontroller.

## 7. Bronnen
- **ADR's:**
  - ADR-0001…0010 en ADR-0015 (aanvaard of gedeeltelijk besloten);
  - ADR-0003 (sync A + C besloten);
  - ADR-0006 (open);
  - ADR-0011…0014 (voorstel).
- **Requirements:** `docs/requirements.md`. Verificatiematrix LC200 RC2: `docs/verification/VM-001-lc200-rc2.md`.
- **HW-documenten:**
  - HW-003 (MSP functioneel);
  - HW-005 (isolatieschakelaar);
  - HW-010 §2a, §5, §10 (systeemkabel, SWD, AUX);
  - HW-013 §4–§8 (LOAD/BYPASS, precheck);
  - HW-016 (orderstatus LC200).
- **Synchronisatie:** SYNC-001 (conflicten C-01…C-17, besluiten D-01…D-15), `docs/sync/HANDOVER-2026-12-13.md`.
- **Veiligheid:** SFA-001, FMEA-001.
