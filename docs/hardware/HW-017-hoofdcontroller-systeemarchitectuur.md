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
                                                        │ Kelvin      │ hoogohmig
   DUT+ ─ hoofdzekering ─ DC-scheider ─ [MSP-plek] ─ busbar ─ patchpaneel ─ 10 × LC200 ─ busbar ─ CH11-shunt ─ DUT−
                                                                          │
                                                    koellichaam = CHASSIS (zwevend, bewaakt door de IMD)
```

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
- **Hoofdlus en vastgelopen logica (nieuw, SFMEA S-1):** TS-PROT-11 eist de heartbeat uit de hoofdlus. Een lus die
  nog draait terwijl een bewakingstaak vastzit, zou de heartbeat toch laten doorlopen. Voorstel: de toggle gebeurt pas
  als elke bewakingstaak in die ronde een vinkje heeft gezet (programmaverloopcontrole), plus de interne
  window-watchdog van de MCU. Geen extra BOM.
- **Interlockingangen (P):** IMD_OK (van de CH11-print, via de isolator), hulpcontact van de scheider (als de scheider
  er een heeft, D-06), een reserve-ingang voor de MSP, en een DNP-jumper voor tests. Elke ingang wordt vóór het armen
  één keer geforceerd (interlocktest, FMEA-001 M-10).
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
daar. **Verlies van de PC-verbinding tijdens een test = afbreken** (veilig, voorstel). WebUI (bijv. via de donor
HF-LPB100) blijft een latere softwarestap.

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
1. **Eén shunt en een hoge-resolutie-ADC** (bijv. de INA228 uit PL240): geen extra vermogensdelen; µV-offset VERIFY.
2. **Een aparte kleine shunt in het testpad van de RD6006**, alleen tijdens de topologietest in de kring.
3. **De eigen stroomuitlezing van de RD6006 gebruiken** (bestaande hardware, scope-regel "eerst bestaande hardware").
   Onafhankelijk van de cellen, maar de nauwkeurigheid is VERIFY in de fabrikantgegevens, en het vraagt een
   datakoppeling MCB ↔ RD6006.

**Open voor het schema:** hoe de RD6006 tijdens de topologietest wordt aangesloten (handmatig op de DUT-klemmen met de
DUT los, of anders), en hoe de IMD meet als de scheider open staat (een actieve meetspanning is dan nodig, de
DUT-spanning ontbreekt).

**Ingebouwde controle:** de topologietest (T-8) verwacht ≈ 5 V en een bekende stroom. Een dode of sterk verkeerde
CH11-meting faalt die test en blokkeert het armen. Dat dekt het lage bereik, niet het bereik van 400 A (SFMEA S-11).

## 6. Centrale vermogensketen (los ingekocht)

| Element | Eis | Status |
|---|---|---|
| Hoofdzekering | DC-afschakelvermogen ≥ 7,3 kA (accu), **≥ 9,6 kA zolang de HiCap-ESR niet gemeten is**; in DUT+ (bij AC/beide polariteiten: O-28) | U (ADR-0004, TS-PROT-08); part O |
| DC-scheider | tweepolig, I_th ≥ 278 A, I_cw gecoördineerd met de zekering, liefst een vooreilend hulpcontact | U (TS-SAFE-06), D-06 O |
| Busbars | 278 A DC / 393 A piek | U (ADR-0007 §3) |
| MSP-plek | ruimte in de kast + aansluiting op de MCB | P (D-01) |

Deze posten kosten geld buiten de JLCPCB-bestelling (D-14, budget).

## 7. Wat zonder MSP niet is opgelost (eerlijk restrisico)

1. **Een lokale fout in BYPASS** voegt de weerstand in, de kring loopt door (HW-013 §4, FMEA-001 L-14; tot 449 W in R,
   `test_config_modes`). Zonder elektronische centrale schakelaar kan het instrument dat niet zelf onderbreken: het
   stopt de heartbeat, meldt, en de scheider is handwerk. Dat botst met TS-SAFE-05 **voor bronnen zonder energiegrens**.
   Beslispunt N-1.
2. **10P1S met de accu** blijft verboden (TS-SAFE-11, C-16).
3. **Een bypass stroomafwaarts** tijdens bedrijf: alleen de zekering (TS-PROT-08).

## 8. Beslispakket voor Vincent

| # | Vraag | Voorstel Claude | Waarom nu |
|---|---|---|---|
| D-01 | MSP ja/nee/alleen footprint | **alleen een aansluiting op de MCB + ruimte in de kast**; MSP na deze bestelling | MCB-schema |
| D-09 | CH11 in de MSP of apart | **apart**, op de CH11-print | CH11-schema |
| D-10 | massanetten | `ISO_GND_11` voor CH11 + IMD; `ISO_GND_21/22` gereserveerd | beide schema's |
| D-06 | scheider met hulpcontact naar de interlock | ja, als ingang op de MCB; part later | MCB-interlock |
| D-05 | RCM | nee in deze bestelling; alleen ruimte voor een kerndoorvoer (ADR-0012) | — |
| D-11, D-12 | RSP = LC200; HDA-002-correcties | formeel sluiten (ingehaald door RC2) | administratie |
| D-14 | budget | **ik heb een bedrag nodig** voor de MCB + CH11-print + de losse inkoop | componentkeuze |
| D-02/03/04/07/08/13/15 | MSP-details, RLC-klem, accu in 10P1S | uitstellen tot de MSP | — |
| **N-1** | BYPASS zonder MSP | bedrijfsbeperking: BYPASS alleen met een energiebegrensde bron (labvoeding, HiCap), niet met de accu, tot de MSP er is; afgedwongen via het testprofiel (zoals TS-SAFE-11) | firmware-eis |
| **N-2** | laag stroombereik CH11 | eerst optie 3 (RD6006-uitlezing) onderzoeken, terugval optie 2 als DNP op de CH11-print | CH11-schema |
| **N-3** | UI | USB-serieel naar een PC; PC-verlies = afbreken | MCB-schema |
| **N-4** | failsafe-bias (HC-3) | op de MCB; JP302/JP303 open op alle LC200's | MCB-schema |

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
