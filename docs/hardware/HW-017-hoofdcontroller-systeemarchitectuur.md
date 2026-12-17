# HW-017 — Hoofdcontroller en centrale keten: systeemarchitectuur (16-12-2026)

**Status: VOORSTEL.** Niets in dit document is aanvaard. Het bouwt voort op `HANDOVER-MAIN-CONTROLLER.md` (taken T-1…T-19,
interfaces, open punten) en herhaalt dat niet. Faalwijzen: `docs/safety/SFMEA-001.md`. Rekenwerk:
`src/thunderstruck/main_controller.py`, `tests/test_main_controller.py`.

Labels: **U** gebruikersbesluit, **P** voorstel, **O** open; bewijsklassen zoals in SYNC-001.

## 1. Randvoorwaarden voor deze fase (Vincent, 16-12)

- **Bestelmoment JLCPCB: 16-01-2027**, samen met LC200 RC2. Het budget is op: wat niet in die bestelling zit, wacht.
- **Route A** (gekozen): controller, CH11 en IMD gaan mee. De centrale vermogensketen blijft zoals aanvaard
  (ADR-0004 #5): hoofdzekering + handmatige DC-scheider + busbars, los ingekocht. De MSP krijgt alleen een
  aansluiting (zie D-01, §8).
- **Modulair en repareerbaar is een harde eis.** Ruimte in de kast is geen beperking: de weerstanden en hun printen
  volgen het koellichaam, de rest van de behuizing is voor deze stap.
- **Proportioneel:** hobby- en labinstrument. Zo weinig printen als kan, zolang ze los te testen en los te vervangen
  zijn. De doorslag geeft de kans dat de print in één keer goed is.
- **LC200 RC2 is bevroren.** De controller past zich aan de LC200 aan.
- **Ontwerpfilosofie (Vincent, 17-12): Cheap Cheap, Modular, Repairable, Self-Diagnosing.**
- **Budget (D-14, review PR #4):** geen deelbudget als ingangseis. Per extra BOM-regel aantonen welke proef of vereiste
  functie anders vervalt, of bestaand materiaal het kan, hoe dat wordt aangetoond en wat de meerkosten zijn
  (`docs/scope.md`, TS-CAP-01). Het doel van €500 voor het instrument blijft staan; de afwijking wordt besproken zodra
  er prijzen zijn.

## 2. Systeemoverzicht

```
                    24 V / 5 A (klasse II, extern)                        PC / laptop (UI, HC-10)
                              │                                                  │ USB
                              ▼                                                  ▼
   ┌───────────────────────── MCB  (SYS_GND) ─────────────────────────────────────────────┐
   │ MCU · RS-485-master (+ failsafe-bias, HC-3) · 2 × heartbeat achter de interlock       │
   │ zoemer · AUX-verdeling (zekering per arm/ventilator) · AUX-meting · MSP-aansluiting   │
   └───────┬──────────────────────┬────────────────────────┬──────────────────┬───────────┘
           │ SATA-arm 1 (5 ×)     │ SATA-arm 2 (5 ×)       │ geïsoleerde link │ interlock-ingangen
           ▼                      ▼                        ▼                  │ (scheider-hulpcontact, …)
     LC200 CH01…05          LC200 CH06…10        ┌── CH11-print (ISO_GND_11) ──┐
                                                 │ CH11 ±400 A, U_DUT           │
                                                 │ IMD-brug + zelftest          │
                                                 └──────┬─────────────┬─────────┘
                                                        │ Kelvin + U  │ hoogohmig (DUT+, DUT− ↔ CHASSIS)
                                         ┌──────────────┘             │
   DUT+ ─ hoofdzekering ─┬─────────── scheider pool 1 ─ [MSP-plek] ─ busbar+ ─┐
                         │ U-tap                                              patchpaneel ─ 10 × LC200
   DUT− ─ CH11-shunt ────┴─────────── scheider pool 2 ─ [MSP-plek] ─ busbar− ─┘      │
         (DUT-zijde van de scheider)                                    koellichaam = CHASSIS (zwevend, IMD)
```

**Positie van shunt en spanningstaps (P, review PR #4):** shunt en U-taps aan de **DUT-zijde** van de tweepolige
scheider. Dan ziet CH11 de bronspanning ook met de scheider open (arm-check T-11 vóór het sluiten) en blijft
`ISO_GND_11` aan DUT− gerefereerd in elke schakelstand. Wat de IMD in elke stand ziet: §5.1.

**Twee printen voor JLCPCB in deze bestelling:**

| Print | Domein | Inhoud | Waarom apart |
|---|---|---|---|
| **MCB** (hoofdcontroller) | `SYS_GND` | MCU, RS-485-master, twee heartbeatuitgangen, hardware-interlock, zoemer, 24 V-ingang en -verdeling naar de twee SATA-armen en de ventilator(en), AUX-meting, aansluiting voor de UI en een gereserveerde MSP-aansluiting | alles op `SYS_GND`: één domein, één print |
| **CH11-print** | `ISO_GND_11` | CH11-stroom (shunt in de DUT−-busbar) en DUT-spanning, IMD-meetbrug met zelftest, geïsoleerde DC/DC en digitale isolator naar de MCB | eigen geïsoleerd domein (ADR-0002, ADR-0006); de meest onzekere print, dus goedkoop opnieuw te maken |

**Los ingekocht (niet JLCPCB):** hoofdzekering met houder, tweepolige DC-scheider, busbars, CH11-shunt (als die niet
op de print zit), 24 V-voeding (al besloten, HW-010 §10), SATA-splitters.

**Regels voor modulariteit en reparatie (P):**
- elke print is los te testen met alleen 24 V en een USB-RS485- of USB-serieel-adapter (zelfde idee als ADR-0007 §7);
- verbindingen tussen printen via gecodeerde connectoren, verschillend per interface; geen soldeerverbindingen tussen
  modules;
- een losse of ontbrekende connector geeft "niet ok" in de interlock (actief-hoge ok-signalen, FMEA-001 M-9);
- Design for Rework volgens HW-008: onzekerheden als DNP-optie of soldeerbrug, testpunten op alle interfacenetten;
- geen veiligheidspad via een serie-element dat open onveilig is (HW-008-regel).

## 3. Massadomeinen

| Net | Waar | Status |
|---|---|---|
| `SYS_GND` | MCB, AUX, systeemkabel, LC200-primair | U (ADR-0002) |
| `ISO_GND_11` | CH11-print: CH11 én IMD, gerefereerd aan DUT− (Kelvin aan de shunt) | **P**, vraagt D-10 |
| `ISO_GND_21` / `ISO_GND_22` | gereserveerd voor de MSP-trappen (aanvoer/retour) | P, niet gebruikt in deze bestelling |
| `CHASSIS` | koellichaam, behuizing; alleen via de hoogohmige IMD-brug met de DUT-polen verbonden | U (O-24, TS-SAFE-12) |

IMD en CH11 op één domein: beide meten op DUT-potentiaal, dus één geïsoleerde DC/DC en één isolator minder.
Gevolg: een fout op de CH11-print kan beide functies raken (SFMEA S-11/S-13); de zelftest en de topologietest dekken dat
deels af.

## 4. MCB

### 4.1 Taken (toewijzing van T-1…T-19)

| Waar | Taken |
|---|---|
| MCB-firmware | T-1…T-10, T-12, T-14…T-17, T-19 (discovery, registry, plausibiliteit, heartbeat, HC-1-afbreken, synchronisatie, laststappen op de trigger, topologieverificatie, precheck, toelating bron × topologie, balanscontrole, thermiek, dutygrens, modusregistratie, fault-reset) |
| MCB-hardware | T-5/T-5a (heartbeatuitgangen), T-13 (interlock), zoemer |
| CH11-print | metingen voor T-8, T-11, T-13, T-14 |
| PC | T-18 (UI): patchconfiguratie, testprofiel, meldingen, logging. **De MCB bewaakt de veiligheid, de PC niet.** |

### 4.2 Heartbeat en interlock

```
 MCU-hoofdlus ──► HB_SW (toggle alleen als alle bewakingstaken deze ronde zijn langsgekomen)
                    │
 INTERLOCK_OK ──►  AND ──┬──► buffer arm 1 ──R_out──► SATA 13–15 arm 1
 (actief hoog,          └──► buffer arm 2 ──R_out──► SATA 13–15 arm 2
  default laag)
```

- **Een statisch niveau houdt geen LC200 aan** (ladingspomp, ADR-0004 #6). Elke "vast hoog" of "vast laag"-fout
  in de AND, de buffer of de lijn is dus veilig. Alleen een fout die zelf flanken maakt, is gevaarlijk (SFMEA S-3, S-5).
- **Per arm een eigen buffer met serieweerstand.** Een kortsluiting op de ene arm (naar A/B of SYS_GND, FMEA-001
  L-7) laat de andere arm werken en beschadigt de bron niet. Budget (`test_heartbeat_series_resistor_budget`, nominaal,
  zonder toleranties): last per arm 2,2 kΩ (1,5 mA, beide armen 3,0 mA); bij een isolatordrempel van 2,0 V mag
  R_out hoogstens 1,1 kΩ zijn. Voorbeeld 330 Ω: 2,61 V aan de module-ingang, 10 mA bij een kortsluiting. De
  definitieve waarde volgt in het schema, met toleranties en het gekozen bronniveau (HC-3).
- **Frequentie:** ≤ 1 kHz (`F_HB_MAX`), periode korter dan de kortste timeout (1,9 ms, ASSUME); minimale frequentie
  VERIFY op het prototype (HW-002 §4.3).
- **Hoofdlus en vastgelopen logica (SFMEA S-1):** TS-PROT-11 eist de heartbeat uit de hoofdlus, maar een draaiende
  lus bewijst niet dat de bewaking verse resultaten heeft. Voorstel (geen extra BOM):
  - de toestemming om te togglen wordt **per ronde verbruikt**;
  - elke bewakingstaak levert per ronde een **vers, geldig resultaat binnen haar eigen deadline**. Een oude vlag, een
    herhaald frame of een antwoord van een andere node vervangt geen ontbrekende deelnemer (sequentienummer + node-ID);
  - plus de interne window-watchdog van de MCU;
  - test: één taak bevriezen terwijl bus en UI doorlopen → heartbeat stopt.
- **Herstel na een stop (SFMEA S-26, review PR #4):** in de LC200 is `GATE_EN = HB_OK & UVLO_OK & GATE_CMD` (U503); FAULT
  zit daar niet in. Een module die nog gevoed is maar stilstaat, kan `GATE_CMD` hoog houden. **Komt de gedeelde
  heartbeat terug, dan gaat die module weer aan met het oude commando.** Regels (P):
  - de heartbeat wordt pas hersteld als **alle tien** modules vers (met nonce) "uit" hebben bevestigd;
  - een module die niet bevestigt of een onbekende uitstand heeft → heartbeat blijft uit; herstel alleen via een
    power cycle van de 24 V (MCU-reset → R512 trekt `GATE_CMD` laag);
  - geen automatische hervatting, ook niet na een nieuwe deelnemerslijst;
  - eis aan de LC200-firmware (nog niet geschreven; geen hardwarewijziging): bij het wegvallen van HB_OK zet de MCU
    `GATE_CMD` laag en wacht op een nieuw, expliciet commando;
  - herstelproef op het prototype: DUT los, `GATE_CMD` hoog gehouden, beide armen hersteld → de gate mag niet aangaan
    zonder de bevestigingsronde (NEEDS-MEASUREMENT).
- **Interlockingangen (P):** IMD_OK (van de CH11-print, via de isolator), hulpcontact van de scheider (als de scheider
  er een heeft, D-06), een reserve-ingang voor de MSP, en een DNP-jumper voor tests. Een vast hoog `INTERLOCK_OK` vóór
  de AND laat `HB_SW` gewoon door (latent, S-4). Daarom wordt vóór het armen **elke ingang apart** geforceerd en het
  effect op **beide fysieke uitgangen** gecontroleerd (FMEA-001 M-10).
- **Grenzen van het bewijs:** de tests rekenen de last en het R_out-budget door, niet de foutisolatie. Eén RS-485-bus
  bedient beide armen; R_out begrenst de bufferstroom maar isoleert de bus niet. Een teruglezing op de MCB ziet geen
  breuk achter het meetpunt. De proef van HW-010 §7 gebeurt daarom op **beide armen met verkeer**, met HB_OK gemeten aan
  het verre eind, op de andere arm en op de gedeelde rail. Ook de laatste flank, de opstart en de werkelijke
  afvaltijd meten (de timeouttest rekent vanaf een aangenomen beginspanning).
- De interlock gate alleen de heartbeat; zonder MSP is er geen tweede uitgang.

### 4.3 RS-485
- **Master in het midden** van twee armen, terminatie aan de verre uiteinden (JP301 op de laatste module van elke
  arm), niet op de MCB (U).
- **Failsafe-bias op de MCB (P, HC-3):** de bias moet op precies één node. Op een module hangt ze aan dát exemplaar;
  wordt die module vervangen of verplaatst, dan verdwijnt de bias. Op de MCB blijft ze staan. Dan staan JP302/JP303
  op alle LC200's open.
- Protocol (HC-2) volgt in de firmwarefase: lage zend-duty van de modules (LDO-warmte O-38/O-42), broadcast-trigger +
  tijdstempels (ADR-0003).

### 4.4 24 V-verdeling
- Eén ingang voor de 24 V-voeding (klasse II of extern, TS-SAFE-12), omkeerbeveiliging, een zekering per SATA-arm
  (~0,55 A worst case per arm, HW-010 §2a) en per ventilator.
- AUX-meting door de MCU: buiten 21,6–26,4 V (ingangsbereik PS401, HW-010 §10) armen geweigerd. Een te hoge
  AUX-spanning raakt alle tien modules tegelijk (SFMEA S-8); de MCB kan dan alleen de heartbeat stoppen en melden.
  Een overspanningsbeveiliging per arm (TVS + zekering) is een voorstel voor de componentfase.

### 4.5 UI (HC-10, voorstel)
USB-serieel naar een PC of laptop: geen display, geen extra BOM. Testprofielen worden op de MCB geladen en draaien
daar. **Hostverlies = verlopen sessie**: de MCB breekt de test af en hervat nooit automatisch; een nieuwe sessie
begint opnieuw bij de precheck (voorstel N-3). WebUI (bijv. via de donor HF-LPB100) blijft een latere softwarestap.

### 4.6 Service
Twee aparte proeven, niet verwarren:
- **communicatietest**: alleen 24 V en een USB-RS485-adapter (discovery, registry, heartbeat zonder last);
- **functietest**: met een bekende belasting en een bekende isolatieweerstand (topologie, CH11, IMD-zelftest).

## 5. CH11-print

| Functie | Eis | Concept (P) |
|---|---|---|
| Stroom, hoog bereik | ±400 A piek, gesynchroniseerd met de cellen (TS-SYS-03, ADR-0003) | shunt in de DUT−-busbar, Kelvin naar de print |
| Stroom, topologietest | 3 A met σ ≈ 40 mA (TS-VER-07) | **zie hieronder** |
| Spanning DUT | DC \|V_gem\| ≤ 16 V, RMS ≤ 16 V, piek ≤ 22,6 V, apart beoordeeld (TS-SAFE-10) | deler naar de ADC, bereik met marge boven 22,6 V |
| IMD | DUT+ en DUT− ↔ CHASSIS, schakelbare brug, zelftest (TS-SAFE-02/09) | brug op `ISO_GND_11`; drempel nog te bepalen (O) |

**De moeilijkste eis: één shunt voor 400 A én 40 mA.** Het dynamisch bereik is 10⁴ (80 dB,
`test_ch11_dynamic_range_is_80_db`). Over 50 µΩ is 40 mA maar 2 µV, over 100 µΩ 4 µV
(`test_ch11_single_shunt_needs_microvolt_resolution`). Dat vraagt offset en drift op µV-niveau. TS-VER-07 staat een apart
meetbereik toe. Drie opties voor het beslispakket (N-2):
1. **Eén shunt en een hoge-resolutie-ADC** (bijv. de INA228 uit PL240): geen extra vermogensdelen; vraagt een
   sluitend onzekerheidsbudget op µV-niveau (VERIFY).
2. **Een aparte kleine shunt in het testpad van de RD6006**: alleen zinvol als de teststroom er werkelijk door loopt en
   de DUT-stroom er nooit door kan.
3. **De eigen stroomuitlezing van de RD6006 gebruiken** (bestaande hardware, scope-regel "eerst bestaande hardware").
   Onafhankelijk van de cellen, maar NEEDS-MEASUREMENT: tegen een onafhankelijke referentie, nulpunt en meerdere punten
   tot 3 A; σ, offset, herhaalbaarheid, insteltijd, CV/CC-overgang, echte uitlezing per masker en uitval van de link.
   Vraagt een datakoppeling MCB ↔ RD6006.

Met optie 2 of 3 test de topologietest het hoge bereik (400 A) van CH11 **niet** mee.

**Wat de topologietest over CH11 bewijst (gecorrigeerd na review PR #4).** De eerdere tekst ("verwacht ≈ 5 V, dus een
dode CH11 faalt") klopte niet:
- 5 V is de instelling van de bron; in 10P1S bij 3 A levert de bron constante stroom en geeft all-on 0,1827 V
  (`test_ch11_voltage_is_not_5_v_in_10p1s`);
- `verification.verify` vergeleek de CH11-spanning niet, en de auto-zero haalde een constante stroomoffset weg. Een
  CH11-spanning die altijd 0 V is, een offset van +1 A of NaN gaf een lege foutenlijst (tegenvoorbeeld ChatGPT).

**Aangepast in het model** (`verification.verify`, `test_verification_rejects_a_dead_or_offset_ch11`, de bestaande
Monte-Carlo-tests blijven zonder valse afkeur):
- eerst geldigheid en volledigheid: ontbrekende maskers of niet-eindige waarden → geen oordeel, afkeur;
- de **ruwe** all-off-stroom van elke cel en van CH11 moet een plausibel nulpunt zijn (≤ 0,5 A, ASSUME), vóór de
  auto-zero;
- **U én I** van CH11 per masker tegen de voorspelling.

**Vrijgavepoort (CA-51, vervolgreview):** `verify` accepteert ook deelreeksen (voor experimenten). Vóór de
vermogensvrijgave controleert `verify_for_release` apart het ontvangen plan: all-off eerst, alle 22 gestructureerde
maskers precies één keer, en elk meetrecord draagt het **actuele** sessiekenmerk van de controller (CA-58, derde
review). Een lege reeks, een ontbrekende single-open, een duplicaat, ontbrekende of lege kenmerken, een gemengde reeks
en een complete maar verouderde reeks blokkeren (`test_release_requires_the_full_mask_plan`,
`test_release_requires_the_current_session`). `verify` zelf blijft ongewijzigd voor experimenten.

**Regels voor de firmware (P):** na een bronwissel opnieuw nulpunt, bronspanning (T-11) en isolatie (T-13); na een
patchwijziging vervalt de hele verificatie. De vergelijking met de open-klemspanning van een LC200 (single-open) werkt
alleen in LOAD: met de A–B-brug in BYPASS is V_A−V_B per definitie nul (HW-013).

### 5.1 Wat CH11 en de IMD zien per toestand

Shunt en U-taps aan de DUT-zijde van de tweepolige scheider (§2). Stand van kennis; de open punten bepalen het
CH11-schema.

| Toestand | CH11 U | CH11 I | IMD ziet | Open |
|---|---|---|---|---|
| Scheider open, DUT aan | bronspanning (T-11 mogelijk) | ≈ 0: nulpuntcontrole | alleen DUT+/DUT− ↔ CHASSIS-pad buiten de bank; **de bank niet** | — |
| Scheider dicht, alle cellen uit | bronspanning | lekstroom | DUT + bank; segmenten achter open cellen alleen via de V-sense-delers (~100 kΩ per cel, ASSUME) | dekking van zwevende segmenten kwantificeren |
| RD6006 op de DUT-klemmen (topologietest) | klemspanning RD6006 | teststroom | idem, met de RD6006 als bron | aansluitwijze RD6006; retour via zijn USB/aarde (VERIFY) |
| Bronwissel RD6006 → DUT | opnieuw T-11 | opnieuw nulpunt | opnieuw T-13 | — |
| DUT-bedrijf | gesynchroniseerd U/I | gesynchroniseerd | periodiek (schakelbare brug) | meetfrequentie IMD |

**Onbedoelde retouren** controleren in het schema: USB van de MCB (alleen `SYS_GND`, gescheiden van `ISO_GND_11`),
instrumentaarde van een scoop op de DUT, en de USB- of netaarde van de RD6006. Een geaarde DUT-pool is volgens SFA-001
een normale conditie; de IMD meldt dan lage isolatie op die pool.

**Gedeeld domein CH11 + IMD (D-10):** uitval van de link is iets anders dan een referentie die verschuift terwijl de
link geldige frames en IMD_OK blijft leveren. Op het prototype apart beproeven: voeding, referentie, stilstaande
meetdata, open Kelvin-draad; IMD op beide polen en bij symmetrische verslechtering, met het effect op de werkelijke
heartbeatuitgangen (NEEDS-MEASUREMENT).

## 6. Centrale vermogensketen (los ingekocht)

| Element | Eis | Status |
|---|---|---|
| Hoofdzekering | DC-afschakelvermogen ≥ 7,3 kA (accu), **≥ 9,6 kA zolang de HiCap-ESR niet gemeten is**; in DUT+ (bij AC/beide polariteiten: O-28) | U (ADR-0004, TS-PROT-08); part O |
| DC-scheider | tweepolig, I_th boven de bankstroom hieronder, I_cw gecoördineerd met de zekering. **Zonder MSP maakt niets hem stroomloos: hij moet zijn functie als DC-lastscheider zelf aankunnen.** Een hulpcontact meldt de stand, maar bewijst niet dat hij stroomloos opent | U (TS-SAFE-06), D-06 O |
| Busbars | bankstroom hieronder; uitvoering zie §6.1 | U (ADR-0007 §3) |
| MSP-plek | ruimte in de kast + aansluiting op de MCB | P (D-01) |

**Bankstroom zonder MSP** (gecorrigeerd na review PR #4; 278 A / 393 A was het voorbeeld mét MSP):
`msp.bank_r_min(with_msp=False)` = 0,05719 Ω → **279,8 A DC** bij 16 V en **395,7 A piek** bij √2 × 16 V
(`test_bank_current_without_msp`). Met de afgeronde 22,6 V uit TS-SAFE-10 is het 395,2 A. Voor dimensionering geldt de
ongeronde (hogere) waarde; de arm-check blijft 22,6 V. Dit zijn modelwaarden vóór extra padweerstand: geen toegelaten
bron, geen continue gebruiksstroom en geen gekozen rating.

Deze posten kosten geld buiten de JLCPCB-bestelling (D-14, budget).

### 6.1 Koperverdeling: standaard getapte rails, middenvoeding (voorstel Vincent, onderzoeken)
- Standaard getapte koperrails (aardrails) op geïsoleerde steunen, gebruikt als **zwevende DUT-geleiders**, één per pool.
- **Middenvoeding:** de hoofdaansluiting in het midden, vijf LOAD-aftakkingen links en vijf rechts.
- Bovengrens per railhelft, 10P1S in LOAD, alle 1 024 maskers bij 16 V DC: **139,9 A**; het centrale aansluitvlak voert
  de volledige **279,8 A** (`test_centre_fed_rails_five_taps_per_side`). Bij de HiCap-startpuls (14,4 V) is de
  beginstroom 222 A (`test_thermal`, HW-001 §5), bij gelijke verdeling ~111 A per helft.
- Centraal aansluitvlak, gemeenschappelijke geleiders, shunt en scheider voeren altijd de volle bankstroom. Geen
  toekenning daarvan aan één M5-aansluiting.
- Vergelijkingsgegevens, geen keuze: Legrand-catalogus 2022/2023 p. 237 noemt voor 12 × 4 mm (M5, 037389) 160/125 A en
  voor 15 × 4 mm (M6, 037433) 200/160 A, bij IP ≤ 30 / IP > 30. De 15 × 4 mm-rail past bij de M6-filosofie. Prijs,
  pulsbelasting, overgangsweerstand en warmte in de echte montage: NEEDS-MEASUREMENT. Vergelijken met donorkoper.
- **Ruimte voor een sommatiekern (D-05):** tussen de scheider en de eerste aftakking een vrij, recht stuk waar beide
  geïsoleerde hoofdgeleiders samen door één eventuele AC/DC-kern kunnen. Geen elektronica in deze bestelling. Een
  verschilmeting ziet geen fout die volledig via de normale retour terugloopt (zoals een vastgelopen module); de
  IMD blijft de functie voor de eerste isolatiefout.

## 7. Wat zonder MSP niet is opgelost (eerlijk restrisico)

1. **"Alle gates uit" is niet hetzelfde als "veilig vóór menselijke interventie"** (TS-SAFE-05). Een gezonde, geopende
   LOAD in serie onderbreekt. Een BYPASS voegt R in, en zijn shunt meet alleen de FET-tak (HW-013 §4). Er blijven paden
   geleiden, bijvoorbeeld:
   - één BYPASS-weerstand over de bron: tot 449 W in R (FMEA-001 L-14, `test_config_modes`);
   - een vastgeleidende LOAD in serie met een uitgeschakelde BYPASS: 16 V over 2 × 0,6 Ω = 13,3 A, terwijl de
     BYPASS-shunt 0 A ziet (`test_stuck_load_in_series_with_bypass`).

   Zonder centrale elektronische schakelaar kan het instrument dat niet zelf onderbreken. Beslispunt N-1: per
   resterend pad het vermogen bij onbeperkte duur of de energie van de bron toetsen, met dezelfde regel als
   `safety.single_cell_string_verdict` (`main_controller.residual_path_verdict`).
2. **10P1S met de accu** blijft verboden (TS-SAFE-11, C-16).
   **10P1S met de HiCap, het hoofdgebruik, blijft geblokkeerd zolang O-33 open is** (route a: gekwalificeerde
   pulsenergie van één cel; route b: "alle gezonde cellen aan"; keuze Vincent). Dit is de doorslaggevende vraag van
   route A. Blokkeert het antwoord de primaire proef, dan wordt D-01 opnieuw beoordeeld.
3. **Een bypass stroomafwaarts** tijdens bedrijf: alleen de zekering (TS-PROT-08).
4. **Twee enkelfouten in één LC200 die met alle gates uit blijven geleiden** (derde review PR #4, SFMEA S-27/S-28):
   - Q101 D-S kort: stroom via RS101 en de bodydiode van Q102. RS101 ziet het.
   - D101 kort: stroom buiten beide FET's en RS101 om. **Alleen CH11 ziet het.** Daarom vergelijkt de MCB de
     CH11-stroom bij elk commando, ook bij alles uit, met de verwachting.

   Een gekwalificeerde weerstand maakt zo'n pad niet veilig: `residual_path_verdict` oordeelt alleen over de weerstand,
   `residual_path_verdict_full` over het hele pad. Een ongekwalificeerd onderdeel houdt het pad *open*
   (`test_resistor_verdict_is_not_a_path_verdict`).

### 7.1 O-33: onderzoeksrichting (opdracht Vincent 17-12)

**Route (a) is de onderzoeksrichting; route (b) mag aanvullend worden onderzocht; de MSP blijft als uitbreiding
beschikbaar (D-01: aansluiting + ruimte).** Geen besluit: HiCap × 10P1S blijft geblokkeerd tot er bewijs is.

**Referentieprofiel** (ideaal, zuiver ohms, gelijke weerstanden, geen ESR, FET- of diodeverlies;
`test_o33_single_cell_hicap_profile`): 200 F in één blijvend geleidende cel van 2 × 1,2 Ω parallel, τ = 120 s.

| Per weerstand | 14,4 V (bedrijfsreferentie, HW-001 §5) | 16 V (bovengrens, apart te onderbouwen) |
|---|---|---|
| beginvermogen | 172,8 W | 213,3 W |
| tijd boven de typeplaat (100 W) | 32,8 s | 45,5 s |
| energie tot volledige ontlading | 10,37 kJ | 12,8 kJ |

De normale stop bij 9 V helpt niet: de fout kan al bij het aansluiten bestaan.

**Stappen voor route (a)**, goedkoopste eerst:
1. **Pulsgegevens van het gemonteerde weerstandstype** opvragen of zoeken (overbelasting tegen tijd, O-26). Methode zoals
   de applicatienotitie van TT Electronics over gewikkelde weerstanden onder puls- en overbelasting; de getallen moeten
   van het werkelijke type komen.
2. **Rekenen met dat profiel** (tijdprofiel, begin- en wikkelingstemperatuur, montage op het GoodWe-koellichaam,
   tolerantie van R en C). Het koellichaam zelf is geen grens: 20,7 kJ is ~10 K over 2,2 kg (HW-001 §5); de wikkeling en
   de overgang naar de behuizing zijn dat wel.
3. **Het hele foutpad** (S-27/S-28): bodydiode van Q102 met `P(t) = I(t)·VF(I,T)` uit de datasheetkrommen, energie
   ≤ VF·C·V₀ (≤ 2 880 C door de diode bij 14,4 V, `test_body_diode_energy_bound_is_charge_times_vf`); RS101; een korte
   D101 en het koper `RES_LO`–`PWR_B` (O-61).
4. **Meting** op één weerstand op het koellichaam met een geladen HiCap via een handschakelaar (TS-THERM-05), eerst bij
   lage spanning; wikkelings- of behuizingstemperatuur loggen. Dat is werk op de werkbank, geen nieuwe print.

**Route (b), aanvullend en zonder veiligheidskrediet** (SFMEA bevinding 9): bij gelijke klemspanning blijft het
beginvermogen per weerstand 172,8 W; tien cellen verkorten alleen de tijd boven de typeplaat tot 3,3 s
(`test_o33_ten_cells_do_not_lower_the_initial_power`), en dat alleen als ze direct en gelijk geleiden. Na een HC-1-stop
of met een geblokkeerde interlock kan (b) niet; (b) heft een stop nooit op.

**Uitwijk:** haalt het primaire profiel met (a) geen bewijs, dan komt D-01 (MSP) terug op tafel. De aansluiting op de
MCB en de ruimte in de kast houden die weg open zonder herontwerp.

## 8. Beslispakket voor Vincent

| # | Vraag | Voorstel Claude | Waarom nu |
|---|---|---|---|
| D-01 | MSP ja/nee/alleen footprint | **alleen een aansluiting op de MCB + ruimte in de kast**; MSP na deze bestelling | MCB-schema |
| D-09 | CH11 in de MSP of apart | **apart**, op de CH11-print | CH11-schema |
| D-10 | massanetten | `ISO_GND_11` voor CH11 + IMD; `ISO_GND_21/22` gereserveerd | beide schema's |
| D-06 | scheider met hulpcontact naar de interlock | ja, als ingang op de MCB; part later | MCB-interlock |
| D-05 | RCM | geen elektronica in deze bestelling; recht stuk voor één sommatiekern om beide geleiders reserveren (§6.1, ADR-0012); donor alleen onderzoeken met een concreet meetdoel | mechaniek |
| D-11, D-12 | RSP = LC200; HDA-002-correcties | formeel sluiten (ingehaald door RC2) | administratie |
| D-14 | budget | geen ingangseis (§1): per BOM-regel de toegevoegde waarde aantonen; €500-doel blijft | — |
| D-02/03/04/07/08/13/15 | MSP-details, RLC-klem, accu in 10P1S | uitstellen tot de MSP | — |
| **N-1** | geleidende paden zonder MSP | per pad en bron het oordeel van `residual_path_verdict`: *permitted* toegelaten, *refused* geweigerd, *open* geweigerd tot de pulsgrens gekwalificeerd is (O-26, O-33). Daarna het hele pad (`residual_path_verdict_full`): elk ongekwalificeerd onderdeel (bodydiode, RS101, korte D101) houdt het *open*. Voorbeeld: één BYPASS-R over de bron is toegelaten met de labvoeding (stroombegrensd), geweigerd met de accu, open met de HiCap. 10P1S met accu blijft geweigerd. Afgedwongen via het testprofiel | firmware-eis |
| **N-2** | laag stroombereik CH11 | eerst optie 3 (RD6006-uitlezing) meten volgens §5; terugval optie 2 als DNP op de CH11-print | CH11-schema |
| **N-3** | UI | USB-serieel naar een PC; hostverlies = verlopen sessie, afbreken, geen automatische hervatting | MCB-schema |
| **N-4** | failsafe-bias (HC-3) | op de MCB; JP302/JP303 open op alle LC200's | MCB-schema |

**Advies ChatGPT (17-12) over wat we werkelijk nodig hebben** (geen besluit):

| Functie | Advies |
|---|---|
| Hoofdcontroller (MCB) | ontwikkelen |
| CH11 en IMD | ontwikkelen |
| Koperen standaardrails | onderzoeken |
| Hoofdzekering en DC-lastscheider | noodzakelijk |
| RD6006 als laag meetbereik | eerst beproeven (O-56) |
| Differentiële stroomsensor | donor onderzoeken, ruimte reserveren |
| Elektronische MSP | voorlopig reserveren |
| Display, wifi, extra bediening | uitstellen |
| RLC-uitbreidingen | uitstellen |

## 9. Planning naar 16-01-2027

| Week | Werk | Klaar als |
|---|---|---|
| 51 (t/m 20-12) | dit document, SFMEA-001, beslispakket | besluiten D-01/09/10/14, N-1…N-4 |
| 52 (21–27-12) | requirements TS-MCB-*/TS-CH11-*, rekenwerk + tests, componentselectie (datasheet + LCSC-voorraad) | VERIFY-waarden gecontroleerd |
| 1 (28-12…3-1) | KiCad-schema's (generator zoals LC200), ERC 0/0, schemareview | review afgerond |
| 2 (4…10-1) | layout + routing beide printen, DRC/pariteit 0/0/0, fab-pakket | delta-review |
| 11…15-1 | JLCPCB-offerte + DFM, voorraad opnieuw ophalen, fabricageakkoord Vincent | — |
| 16-01 | bestelling (alleen op opdracht van Vincent) | — |

Firmware (protocol HC-2, discovery, heartbeat) blokkeert de bestelling niet en loopt na het schema door.
