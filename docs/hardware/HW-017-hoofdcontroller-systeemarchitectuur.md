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
- **Dimensioneren op de eenmalige piek, niet op continu (Vincent 18-12).** Halfgeleiders op gepulste stroom, SOA en
  transiënte thermische impedantie Z_th(t_p) bij de pulsduur; koper, verbindingen en zekering op I²t; de koeling bepaalt
  alleen de wachttijd tot de volgende puls. Continue ratings zijn hier geen ontwerpcriterium.
- **Budget (D-14, review PR #4):** geen deelbudget als ingangseis. Per extra BOM-regel aantonen welke proef of vereiste
  functie anders vervalt, of bestaand materiaal het kan, hoe dat wordt aangetoond en wat de meerkosten zijn
  (`docs/scope.md`, TS-CAP-01). Het doel van €500 voor het instrument blijft staan; de afwijking wordt besproken zodra
  er prijzen zijn.

## 2. Systeemoverzicht

> **17-12: de printindeling hieronder is vervangen door HW-019** (MCB + vermogenspadmodule met piggybacks + gekochte
> fancontroller + RLC-cellen). De functies in dit document blijven gelden.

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
| MCB-hardware | T-5/T-5a (heartbeatuitgangen), T-13 (interlock), zoemer, **LEM-ingang** (comparator naar de interlock + ADC, §7.1) |
| CH11-print | metingen voor T-8, T-11, T-13, T-14, **spanningsval per pool over de scheider** (§7.1) |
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
| Busbars | gedimensioneerd naar het koellichaam (≤ 41,8 A RMS + pulsen), niet naar de bankstroom: HW-018 §5 | U (ADR-0007 §3) |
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
- **Sommatiekern (D-05, besloten 17-12):** tussen de scheider en de eerste aftakking een recht stuk waar beide
  geïsoleerde hoofdgeleiders samen door de LEM gaan (§7.1).

## 7. Detecteren en bemiddelen: wat de MCB doet per fout

De LC200 RC2 en de weerstanden zijn een gegeven (Vincent 17-12). Ze worden niet veranderd of opnieuw beoordeeld. De taak
van de MCB is **elke fout zien en erop reageren** met de middelen die er zijn.

**Middelen die de MCB heeft** (geen extra hardware):
- **R1** per module uit via RS-485;
- **R2** beide heartbeats stoppen (alle gates uit, hardware);
- **R3** gezonde cellen gericht aan, om de stroom en energie van een energiebegrensde bron te verdelen;
- **R4** zoemer en melding met een concrete handeling ("open de scheider");
- **R5** armen blokkeren tot de oorzaak is opgeheven, en loggen.

### 7.1 Fysieke fouten: hier zit de echte detectie (Vincent 17-12)

De vier metingen hieronder zijn de hardware die de MCB en de CH11-print nodig hebben. Ze zien het verouderen en falen van
de dingen die het zwaar hebben. De systeemfouten in §7.2 zijn software en vragen geen extra sensor.

**1. Verschilstroom (DC + AC) met één LEM om beide busbars (U, Vincent).** Onderzoek naar sensor, mal en isolatie: HW-018.
- De twee hoofdgeleiders gaan samen door één sensor (sommatie, ADR-0012). Normaal is de som nul.
- Een verschilstroom betekent dat de bron niet meer geïsoleerd is: er loopt stroom naar aarde, en de situatie is niet
  meer veilig.
- Dit is de **eerste aanwijzing dat een weerstand faalt**. Gewikkelde weerstanden falen niet in kortsluiting, maar
  open of naar de behuizing, en die behuizing ligt op het koellichaam (CHASSIS).
- Twee grenzen: een waarschuwing (trend, melden) en een afschakelgrens (R2, R4, R5). De waarden volgen uit de
  gekozen LEM en een meting (O-62).
- Comparator en ADC zitten op de meet-piggyback van de vermogenspadmodule; LEK_OK gaat als eigen actief-hoge draad naar
  de interlock-AND op de MCB, onafhankelijk van busverkeer (HW-019 §2, vierde review).
- **Samen met de IMD:** in het zwevende systeem geeft de eerste fout naar CHASSIS nog geen stroom
  (`test_floating_system_first_fault_gives_no_residual_current`). Die ziet de IMD, als dalende isolatieweerstand. De
  LEM ziet het zodra er een pad is: een geaarde DUT-pool, een scoopmassa, de voertuigmassa of een tweede fout. De IMD
  meet periodiek, de LEM continu. Samen dekken ze "isolatie wordt slechter" en "er loopt nu stroom".

**2. Spanningsval over de scheider, per pool (U, Vincent).**
- De scheider is de **veiligheidsscheiding** voor veilig werken: luchtafstand tussen de weerstanden en het mogelijk
  spanningvoerende deel. Nu een handschakelaar, later misschien een relais; voor de meting maakt dat niet uit.
- Kelvin-taps aan beide zijden van elke pool. ΔV / I_CH11 geeft de contactweerstand. Per test komt er een profiel
  (R tegen stroom en tijd), en over de tests heen een trend: meer spanningsval betekent slechtere geleiding en een
  hogere weerstand.
- Grootte bij 279,8 A: 14 / 56 / 140 mV over één pool bij 50 / 200 / 500 µΩ, en dan 3,9 / 15,7 / 39 W in het contact
  (`test_contact_drop_profile_needs_load_current_not_the_3_a_test`).
- **Het profiel komt uit de echte teststroom, niet uit de topologietest.** Bij 3 A is één LSB 33 µΩ, bij de lastpuls
  0,35 µΩ. Met ΔV/ΔI tussen twee stroompunten valt de thermospanning weg (`isolation_switch.dynamic_resistance`).
- Bonus zonder hulpcontact: met de scheider open staat de bronspanning over het contact, en dat is open, dicht of
  twijfel (`contact_state`). Twijfel = nooit armen.
- De taps liggen op DUT-potentiaal, dus de meting zit op de **CH11-print** (`ISO_GND_11`), naast de U-taps die er al
  zijn: twee extra kanalen, elk met een mV-bereik (dicht) en een V-bereik (open).

**3. Open weerstand.**
- Per module de eigen U en I van de LC200 (bestaand): 0,6 Ω gezond, 1,2 Ω bij één open weerstand (de stroom halveert),
  oneindig bij beide open of een losse draad. Ertussen: drift, een trend om te volgen (`test_open_resistor_halves_the_module_current`).
- Bevestiging met de twee NTC's: een open weerstand blijft koud (asymmetrie, TS-THERM-02).
- Puur MCB-software op data die er al is.

**4. Weerstand naar de behuizing.** Valt onder 1: de IMD ziet de isolatie dalen, de LEM ziet de stroom zodra er een
pad is. Reactie: afschakelen, melden, de module aanwijzen. Door per masker te kijken welke cel het lek laat veranderen,
kan de MCB de foute module vinden: de topologietest met de IMD erbij.

### 7.2 Systeemfouten (software, geen extra sensor)

| Fout | Ziet de MCB via | Reactie |
|---|---|---|
| Cel geleidt terwijl uit (vastgelopen FET, S-20/S-27) | "stroom terwijl uit" van die module (RS101), CH11 ≠ verwachting, NTC-stijging van die cel | test afbreken; bij de **HiCap**: R3, de gezonde cellen aan zodat de energie verdeeld wordt en de puls korter is; bij de **accu** of een onbekende bron: R3 niet (dat verhoogt de stroom), wel R2, R4 "open de scheider", R5 |
| Stroom buiten de FET's om (D101 kort, S-28) | alleen CH11 ≠ verwachting, ook bij alles uit | R2, R4 "open de scheider", R5; de module markeren in de registry |
| Pad door een BYPASS-weerstand met gates uit (S-16) | CH11-stroom na "alles uit" | als hierboven; het testprofiel weigert vooraf de combinaties waar dit niet te verdragen is (N-1) |
| Weerstand te warm (TS-THERM-06) | NTC per weerstand | derating, daarna testinhibit en melding (TS-THERM-07) |
| Communicatie weg (S-7) | timeouts | HC-1: R2, test afbreken |
| Module reageert niet of bevestigt "uit" niet (S-26) | geen verse bevestiging | heartbeat blijft uit; herstel alleen na een power cycle |
| 24 V buiten bereik (S-8, S-9) | AUX-meting | R2, R5 |
| Isolatiefout (TS-SAFE-04) | IMD_OK laag | interlock → R2 (hardware), R4, R5 |
| Bron te hoog of verkeerde polariteit (TS-SAFE-10) | CH11 U vóór het armen | R5; tijdens bedrijf R4 |
| Patch klopt niet (TS-VER) | topologieverificatie, vrijgavepoort | R5 |
| Externe kortsluiting stroomafwaarts (S-17) | CH11 | de zekering onderbreekt; MCB: R2, R4, R5 |

**Wat bewust bij de mens blijft:** de DC-scheider openen. Zonder MSP kan de MCB een geleidend pad buiten de FET's om
niet zelf onderbreken. Hij moet het dus snel zien en duidelijk melden. De MSP-aansluiting op de MCB (D-01) houdt de weg
open om dit later te automatiseren. De MCB-firmware is daar al op voorbereid, want "open de scheider" wordt dan een
uitgang in plaats van een melding.

**10P1S met de HiCap (O-33):** met bovenstaande reacties wordt dit een vraag voor het testprofiel: is R3 plus melden
voldoende? Dat beslist Vincent. Het is geen ontwerpwijziging aan de LC200.

## 8. Beslispakket voor Vincent

| # | Vraag | Voorstel Claude | Waarom nu |
|---|---|---|---|
| D-01 | MSP ja/nee/alleen footprint | **alleen een aansluiting op de MCB + ruimte in de kast**; MSP na deze bestelling | MCB-schema |
| D-01 richting (U, Vincent 18-12) | vorm van de latere MSP | railstructuur: vermogens-MOSFET's direct op de koperrails, de rails als koeling (voorstel HW-017 §10) | na deze bestelling |
| O-33 (U, Vincent 18-12) | HiCap-startmotorproef | **eigen module**, die samenwerkt met dit systeem; geen vraag voor deze bestelling | later |
| D-09 | CH11 in de MSP of apart | **apart**, op de CH11-print | CH11-schema |
| D-10 | massanetten | `ISO_GND_11` voor CH11 + IMD; `ISO_GND_21/22` gereserveerd | beide schema's |
| D-06 | scheider met hulpcontact naar de interlock | ja, als ingang op de MCB; part later | MCB-interlock |
| D-05 | RCM | **U (Vincent 17-12): wel.** Eén LEM om beide busbars, DC + AC verschilstroom, comparator naar de interlock + ADC op de MCB (§7.1). Type: donor of nieuw (O-62) | MCB-schema, mechaniek |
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

**Bijgewerkt 17-12 (na HW-019).** Niet meer twee printontwerpen, maar **drie noodzakelijke en één optioneel**:

| # | Print | Massadomein | Status richting 16-01 |
|---|---|---|---|
| 1 | Hoofdcontroller (MCB) | `SYS_GND` | nu ontwikkelen |
| 2 | Vermogensprint (shunt, Kelvin-taps, delers, IMD-bruggen, LEM-connectoren) | hoogstroompad | nu ontwikkelen |
| 3 | Meet-piggyback A (V1–V5, S1/S2, IMD-schakeling, ADC, MCU, IMD_OK/LEK_OK) | `ISO_AGND`/`ISO_DGND` | nu ontwikkelen |
| 4 | Scope-piggyback B (geïsoleerde BNC-uitgangen) | eigen ISO-domein | **optioneel, later**; vermogensprint houdt de connector vrij |
| 5 | **FET-driverprintje fase 0** (§10.1), 2 × nodig, 5 × gemaakt; geschroefd op gate/source van de SOT-227 | eigen zwevend domein per FET | **nu ontwikkelen** (Vincent 18-12) |

Prioriteiten (Vincent via ChatGPT, 17-12):

| Onderdeel | Prioriteit |
|---|---|
| Hoofdcontroller, vermogensprint, meet-piggyback A | nu ontwikkelen |
| STOP en hardware-interlock | nu uitwerken |
| NTC's op de verbindingen, bankspanningsindicatie | meenemen als voorstel |
| BNC-trigger | voorbereiden (aansluiting en isolatie, onderdeel optioneel bestukt) |
| Scope-piggyback B | later |
| Elektronische MSP | alleen aansluiting reserveren, afhankelijk van O-33 |
| RLC | arm C voorbereiden, kwalificatie later |
| Display en wifi | later |
| Fase 0: 2 × SOT-227-FET (plus en min) + driverprintje | nu (Vincent 18-12); **geen temperatuurbewaking** op de FET's |

**O-33 loopt parallel.** De startmotorproef met de HiCap is de reden dat dit instrument er is. Het profielbesluit
(HiCap × 10P1S) blijft bij Vincent; het onderzoek gaat door naast het printwerk en houdt de MSP-aansluiting open.

Planning (AUDIT-002 p. 9, overgenomen als P):

| Datum | Werk | Klaar als |
|---|---|---|
| 20-12 | toestanden en aansluitingen: alle paden bron → last, enkelpolige variant, STOP, voedingsverlies | Vincent koppelt beschikbare delen |
| 23-12 | grenzen vóór de schema's: stopgeheugen, pinmatrix, uiterste AUX-spanning, lek over open contacten, meetfouten, restpad | open punten zichtbaar |
| 27-12 | MCB-schema en kandidaatonderdelen voor alle drie; MSP-ruimte vrij | datasheets, connectoren, footprints |
| 03-01 | drie schema's met ERC; ChatGPT volgt elke relevante fout van ingang tot gate | blokkades voor layout opgelost |
| 10-01 | layout en fabricagebestanden (DRC, pariteit, retouren, 3D, Gerbers, BOM, CPL) | delta-review |
| 14-01 | offerte, voorraad, fabrikantcontrole, herbouw uit schone bron | — |
| 15-01 | **Vincent beslist per print** (revisie, aantallen, kosten, open proefvoorwaarden) | — |
| 16-01 | bestelling (alleen op opdracht van Vincent) | — |

Firmware (protocol HC-2, discovery, heartbeat) blokkeert de bestelling niet en loopt na het schema door.

## 10. Richting MSP: MOSFET's op de rails (Vincent 18-12, voorstel P, na deze bestelling)

- **Idee Vincent:** een vermogens-MOSFET die direct op de rails zit en de rails als koeling gebruikt.
- **Uitwerking (P):** MOSFET's met de drain op de koelvlag (TO-247 met boutgat, of TOLL), gebout of gesoldeerd op de rail.
  De vlag is de drain, dus de rail is dat knooppunt. Voor een tweerichtingsschakelaar (back-to-back) **met gemeenschappelijke
  source**: de FET's van richting 1 op de ingangsrail, die van richting 2 op de uitgangsrail, de sources verbonden met een
  korte koperstrip. Elke rail koelt zijn eigen FET's, en één gatedriver volstaat (referentie = de strip). Driverprintje
  erboven, zoals bij de LC200: vermogen onder, elektronica erop.
- **Alternatief gemeenschappelijke drain** (alle vlaggen op één middenblok): één koelblok, maar twee gescheiden
  gatereferenties. Minder geschikt.
- **Correctie (Vincent 18-12: "de pootjes zijn erg dun"):** terecht. Bij TO-247/TOLL beperken de pootjes en bonddraden
  de stroom, niet de chip; datasheets geven daarvoor een aparte pakketgrens ("package limited"). TO-247 kan alleen met
  meerdere parallel zodat elk pootje een deel draagt.
- **SOT-227 (ISOTOP) is daarom de betere kandidaat:** source en drain op schroefklemmen (geen dunne pootjes), de
  geïsoleerde bodem gebout op de rail of het koellichaam. Elektrisch los van de rail, thermisch wel erop. Losschroeven
  en vervangen kan (repareerbaar). Nadeel: prijs per stuk en afmeting; te toetsen als die module aan de beurt is.
  Mijn eerdere afwijzing ("koelt niet via de rails") was onjuist: de geïsoleerde bodem kan juist op de rail.
- **Montage (Vincent 18-12): bodem op het metaal van de GoodWe-behuizing.** De geïsoleerde bodem houdt CHASSIS los van
  de DUT-potentiaal, dus het zwevende concept en de IMD blijven intact (alleen de kleine koppelcapaciteit van de bodem
  komt erbij). Voorkeur: een vlak stuk van de **behuizingswand, niet het weerstandskoellichaam**, anders deelt de MSP het
  budget van 77–100 W (A2-03). Vlakke plek, warmtepasta of -pad, aanhaalmoment volgens de datasheet.
- **Toets voor deze module (Vincent 18-12):** de eenmalige piek. Per FET ΔT_j = P × Z_th(j-c)(t_p) bij de pulsduur (~6 s
  in het HiCap-model), het gepulste stroom- en SOA-gebied inclusief afschakelen bij piekstroom, en de klemmen op I²t.
  De wand/rail bepaalt vooral het herstel tussen pulsen.
- **Ruwe orde van grootte (geen ontwerpwaarde):** 4 parallel per richting van ~1 mΩ geeft samen ~0,5 mΩ; bij 280 A is dat
  ~39 W, 10 s ≈ 0,4 kJ, verdeeld over twee rails van ~26 J/K elk (25 mm², 0,3 m): ~8 K per rail. Onderdelen en
  waarden komen bij het ontwerp van die module.

### 10.1 Fase 0: schakelende vaste bank (Vincent 18-12, U voor de richting; onderdelen VERIFY)

- **Besluit Vincent:** twee gelijke N-kanaal-SOT-227-FET's, één in de plus en één in de min, in plaats van een P- en een
  N-FET. Een P-FET met dezelfde weerstand bestaat niet (gaten zijn 2 à 3 × trager); zes P-FET's parallel kosten zes keer
  zoveel. Eén type = één reservedeel.
- **Kandidaat:** IXFN420N10T (C508471). Datasheetwaarden via ChatGPT (18-12, Littelfuse-datasheet via Mouser; door mij
  niet zelf ingezien, alle bronnen gaven 403/HTML): 100 V; R_DS(on) ≤ 2,3 mΩ; **aansluitingen max. 200 A RMS**; 1 000 A
  puls (thermisch begrensd); R_th(j-c) 0,14 K/W; Q_g 670 nC typ.; geïsoleerde bodem 2 500 V RMS/1 min; E_AS 5 J.
  - De pulsstroom van 200 A × 4 s zit **precies op** de RMS-grens van de aansluitingen. Dat is een continue grens, dus
    voor 4 s toelaatbaar; de inschakelpiek van de startmotor is kort (kleine I²t). Kwalificeren op het prototype.
  - Twee polen in serie: samen ≤ 4,6 mΩ, ≤ 0,92 V bij 200 A. Bij een weerstandsbank is dat gewoon een deel van de last
    (U aan de bank en I met de LEM worden gemeten), geen meetfout.
- **Donorhardware (ChatGPT 18-12, onderzoeksalternatief, geen wijziging):** heftruck-/palletwagencontrollers, zware
  BMS-printen (back-to-back met gemeenschappelijke source), 48V-accuschakelaars. Bruikbaar voor koper, shunts,
  Hall-sensoren en koeling. Voor de schakelfunctie zelf voorkeur voor nieuwe onderdelen met bekende herkomst;
  een driefasen-controller is niet direct een serieschakelaar (bodydiodes, DC-link).
- **Gatesturing (Vincent 18-12): twee identieke, geïsoleerde drivers**, één per FET, elk met een eigen zwevende
  voeding (B2412S, al in de BOM) en een geïsoleerde ingang. Ook de min-FET, hoewel die low-side zou kunnen: de besturing
  hangt dan nooit galvanisch aan het vermogenscircuit (geen massasprong bij 200 A die de logica raakt), en het is één
  driverontwerp en één reservedeel. Een hangende driver houdt maar één FET aan.
- **Driverprintje (P, datasheet nog te controleren):** B2412S + geïsoleerde driver NSi6601B-DSPR (C5307513; volgens de
  LCSC-lijst 10–32 V aan de uitgang, past bij 12 V) + pull-down G-S + overbrugde zenerplek voor negatieve gatespanning.
  Afgewezen: UCC23513 (vraagt volgens de lijst ≥ 14 V, dus een tweede DC/DC-type) en kant-en-klare modules.
- **Geen temperatuurbewaking op de FET's (Vincent 18-12):** één puls is per FET orde 0,7 kJ in de behuizingswand.
- **Oriëntatie (keuze bij het ontwerp):** beide FET's sperren de normale ontlaadrichting → twee onafhankelijke
  onderbrekingen tegen "blijft aan" (A2-03). Terugstroom loopt dan via de bodydiodes en wordt niet tegengehouden:
  verkeerd aansluiten mechanisch onmogelijk maken (verschillende boutmaten), zekering in de aanvoer. Tegengesteld
  oriënteren spert beide richtingen, maar geeft maar één onderbreking per richting.
- **Startmotor:** vrijloopdiode over de motor (kandidaat LGK2S16045, C3010118, VERIFY), kleine TVS per FET voor de
  kabelinductantie.
- Dimensioneren op de eenmalige piek (§2), bodem op de behuizingswand (§10).
- **Relais (Vincent 27-12, 2 × besteld):** "WM686 / JH-180, DC24V-200A", 4 polen (30/87 hoofdcontact, 85/86 spoel),
  maakcontact, spoel 24 V / 2,4 W (≈ 0,1 A). Alle waarden volgens de verkooplijst, **geen datasheet**: de 200 A is
  ongetoetst, contactweerstand en DC-afschakelvermogen zijn onbekend (VERIFY op het prototype).
  - **Voorstel (P, niet aanvaard): hybride schakelaar.** Relais in serie met de FET van dezelfde pool. Volgorde: relais
    dicht → FET aan → puls → FET uit → relais open. Het relais schakelt dan nooit stroom (geen vonk, geen inbranden),
    de FET doet het schakelen. Het relais geeft wat de FET niet kan: een galvanische onderbreking zonder bodydiode
    (houdt ook terugstroom tegen) en een tweede onderbreking als een FET kort faalt.
  - Omdat het relais niet onder last opent, volstaat een gewone vrijloopdiode over de spoel. Spoelsturing vanaf de MCB:
    low-side FET zoals de zoemer (AO3400A, §5.5 HW-020).
  - **Vóór de printen er zijn:** relais alleen, twee polen, als handbediende proefschakelaar met de weerstandsbank. Dan
    schakelt het wél stroom: eerst bij lage stroom en spanning, en een zekering in de aanvoer van de bron.
  - Het relais vervangt de handmatige DC-lastscheider niet (§6): die moet zichtbaar en met de hand open kunnen.
- **Relatie met eMeSiX-Bike-StarterPack (24-12):** het StarterPack (Smart Start Battery, HiCap) is de DUT. De
  fase-0-schakelaar en de meting horen bij Thunderstruck; het StarterPack zelf gebruikt op de motor de OEM-startcontacten.
