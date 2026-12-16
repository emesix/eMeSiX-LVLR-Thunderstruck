# HW-007 — LC200 rev. A prototype, release candidate 1 (13-12-2026)

> **RA-001 (13-12-2026):** de risicoanalyse vond drie ontwerpfouten en één rekenfout die vóór de bestelling opgelost
> moeten worden: R1 montagegaten/isolatie, R2 J103/J105, R3 MCU-pinnen op veiligheidsnodes, R4 LDO-dissipatie. Deze RC1
> wordt daarom **niet besteld**; voorstel RC2 in `docs/reviews/RA-001.md`.

Status: **release candidate ter review** (ChatGPT via de PR, Vincent beslist). **Geen bestelling** zonder
expliciete opdracht van Vincent. Doel: twee prototypes. Geen serieproductie, geen HiCap-hoogstroomtests vóór de
criteria van §5.3.

Labels: **[F]** fysiek gemeten (Vincent), **[A]** afgeleid uit metingen, **[V]** voorgesteld (layoutkeuze,
open voor review), **[B]** berekend met test, **[D]** datasheet gecontroleerd.

## 1. Inhoud van het bestelpakket
`hardware/lc200/kicad/fab/lc200-rev-a-rc1/` (gegenereerd met `tools/fab_rev_a.py`):

| Bestand | Inhoud |
|---|---|
| `lc200-rev-a-rc1_gerber.zip` | Gerbers F/In1/In2/B.Cu, paste, silk, mask, Edge.Cuts, Excellon PTH + NPTH (mm), boorkaarten, job-file |
| `lc200-rev-a-rc1_bom_jlcpcb.csv` | JLCPCB-BOM: alleen onderdelen met LCSC-nummer, niet DNP, niet handmontage |
| `lc200-rev-a-rc1_cpl_jlcpcb.csv` | CPL (Designator, Mid X, Mid Y, Layer, Rotation); oorsprong linksonder; alles `Top` |
| `lc200-rev-a-rc1_bom_full.csv` | volledige lijst met status en kolom `Assembly` (JLCPCB / hand / DNP / OPEN) |
| `lc200-rev-a-rc1_assembly_top/bottom.pdf` | montagetekening (designators staan op Fab, niet op de silk) |

BOM en CPL bevatten precies dezelfde 113 onderdelen (`fab_rev_a.py` stopt bij een verschil;
`test_jlcpcb_bom_and_cpl_list_the_same_parts`).

## 2. Printopbouw en indeling
| Parameter | Waarde | Label |
|---|---|---|
| Contour | **50 × 107 mm**, rechthoek | [V] |
| Lagen | 4: F.Cu signaal + vermogen, **In1 massavlak** (ISO_AGND / SYS_GND, routing verboden), In2 signaal + ISO_DGND/SYS_GND-vulling, B.Cu signaal + vermogen | [V] |
| Koper | rekenclaims gaan uit van **1 oz (35 µm) buitenlagen**; binnenlagen niet meegerekend | [V], opbouw kiezen bij bestelling |
| Assemblage | **enkelzijdig SMT** (alle 113 JLCPCB-onderdelen boven); onderzijde alleen de bedrade NTC's (hand) | Vincent 13-12 |
| Montagegaten | 4 × M3 (Ø 3,2 NPTH): H1 (2,6; 27), H2 (47,4; 27), H3 (2,6; 84,5), H4 (47,4; 84,5) mm vanaf linksboven | [V] |
| Min. spoor / ruimte | 0,15 / 0,15 mm; freerouting-verjongingen tot 0,10 mm bij fijne pads | [V], JLCPCB-capaciteit [V] bij bestelling |

Indeling van boven naar onder:
1. **SYS-domein:** daisy J301/J302, RS-485, primaire LDO.
2. **Barrière:** **4 mm koperloze band** (rule area op alle lagen). Gelijk aan de kruip- en luchtweg van de CA-IS3742LN SOIC16-NB: 4 mm [D] (datasheet v1.05 p.7). H1/H2 liggen in de band.
3. **PWR_A-eiland:** J101, J103, J105.
4. **Geïsoleerd domein:** boven het weerstandslichaam.
5. **Vermogenstrap:** aan het RES_LO-einde.

Isolator U301 en DC/DC PS401 staan rechts. De celzijde heeft zo naast het PWR_A-eiland een corridor. Bij PS401 versmalt
de band tot ±0,3 mm tussen pin 2 en 3: daar geldt de pinsteek van de module zelf (2,54 mm, kopergat 0,74 mm). Dat is
functionele isolatie, **geen** claim over basis- of versterkte isolatie.

### 2.1 Weerstandspaar (Vincent, 13-12-2026)
| Maat | Waarde | Label |
|---|---|---|
| Profiel | 15 × 15 mm, lengte behuizing 60 mm, lip 6 mm, breedte per weerstand 21 mm | [F] |
| Breedte paar (lippen naar buiten) | 41,99 mm (nominaal 42) | [F] |
| Lengte incl. aansluitdraden | 85 mm | [F] |
| Gaten | Ø 3,5 mm, twee per lip; binnenranden 40,7 mm uit elkaar; lip-buitenrand → gatrand 1,4 mm | [F] |
| Hartafstand langs | 44,2 mm | [A] |
| Lip-buitenrand → gathart | 3,15 mm | [A] |
| Hartafstand dwars | 35,7 mm | [A] |
| Gatcoördinaten (oorsprong linksonder paar) | (3,15; 7,90) (3,15; 52,10) (38,85; 7,90) (38,85; 52,10) | [A]; symmetrie langs nog fysiek bevestigen |
| Positie onder de print | gecentreerd (x = 4…46 mm), RES_HI-einde lichaam op y = 22 mm | [V] |

Het paar staat als referentie op `User.1` in de PCB, niet als koper. De print draagt geen klemkracht. Bevestiging
gebeurt met H1–H4 aan de klembehuizing, die nog ontworpen wordt en zich aan de print aanpast (voorstel).

## 3. Vermogenspad en Kelvin
- **Stroompad.** PWR_A (J101, M6-gat Ø 6,4) → J103/J105 → weerstanden → J104/J106 → RES_LO-pour → drain Q101. Source
  Q101 → ISO_GND → shunt RS101 → SRC_B → source Q102. Drain Q102 → PWR_B-pour → J102.
- **Lagen.** Alle vermogensnetten staan als pour op alle vier lagen, gestikt met 140 via's. Elke vermogens-pour heeft
  ≥ 10 via's (`test_power_pours_are_stitched_on_every_layer`).
- **FET-oriëntatie.** Beide TOLL's 270°: drains naar de printrand, sources en shunt naar het geïsoleerde domein. Geen
  enkel signaal kruist de 28 A-band.
- **Kelvin.** De taps op de binnenrand van de shuntpads zijn met de hand getrokken: RS101 → R201/R202 → C201 →
  U201, alles op F.Cu en symmetrisch (lengteverschil < 0,05 mm, `test_kelvin_pair_is_symmetric_and_on_top`). De
  DRC-uitzondering in `lc200.kicad_dru` geldt alleen voor tap-spoor tegen eigen pad binnen de courtyard van RS101.
- **Massaster (ADR-0002).** NT104 (ISO_DRV_GND) en NT201 (ISO_AGND) zitten aan de bovenrand van de ISO_GND-pour,
  naast de source van Q101 (`test_driver_and_analog_returns_tie_at_the_q101_source`).
- **Reviewpunt R-1.** De gate van Q101 is TOLL-pin 1 aan het binnenste einde van de leadrij. Hij ligt daardoor
  tussen de twee Kelvin-taps en verlaat de shuntspleet in het midden, via In2. Op het prototype I_FAST bij uitschakelen
  met de scoop bekijken. Het ingangsfilter R201/R202/C201 (τ 0,2 µs) dempt, maar dat is niet gemeten.

## 4. Controles
| Controle | Resultaat | Bewijs |
|---|---|---|
| ERC | 0 / 0 | `tools/check_all.sh` → `docs/sync/results/erc.rpt` |
| DRC + schema-pariteit | **0 overtredingen, 0 onverbonden, 0 footprintfouten** | idem, `drc.rpt` |
| Netlijst KiCad = ontwerpbron | 91 netten | `test_committed_schematic_matches_design` |
| Domeinscheiding | geen SYS-spoor of -via onder de band, geen celspoor erboven; alleen U301/PS401 raken beide domeinen | `test_no_copper_crosses_the_barrier`, `test_only_isolator_and_dcdc_bridge_the_domains` |
| Drain-pours | RES_LO en PWR_B 19,8 / 28,1 mm breed: elk ≥ IPC-2221 voor 14 A bij 20 K (twee buitenlagen parallel); RES_LO zelfs op F.Cu alleen ≥ 19,5 mm voor 28 A | `test_drain_pours_meet_ipc2221…` [B] |
| Hals source → shunt | 3,25 × 6,2 mm op F.Cu alleen: 0,26 mΩ, **0,20 W bij 28 A** (minder dan de shunt, 0,39 W) | `test_source_neck…` [B] |
| AUX24-daisystam | 1,5 mm op B.Cu ≥ 1,37 mm (IPC-2221, 3 A per pin, 10 K) | `test_aux24_daisy_trunk…` [B] |
| Draadpads | gat 2,5 mm, pad 6 mm | `test_wire_pads_take_2_5_mm2_copper` |
| FET-thermiek | 28 A × 2 mΩ = **1,57 W per FET**; met de datasheet-R_thJA (40 K/W max, referentiebord) zou dat ~63 K zijn. **Continu 28 A is thermisch niet aangetoond**; IR-meting op het prototype (O-35) | `test_continuous_worst_case_fet_loss…` [B] (oriëntatie) |
| CA-33 thermische reservering | twee B.Mask-vensters onder Q101/Q102 (blank koper RES_LO/PWR_B) voor een **elektrisch isolerende** gap pad naar de klembehuizing; niet bestukt | `test_ca33_bottom_mask_windows…` |
| NTC-pads | onderzijde, binnen het profiel van elke weerstand, midden lichaam | `test_ntc_pads_on_the_bottom…` |

### 4.1 Footprints tegen de fabrikantdocumenten (13-12-2026)
Gecontroleerd tegen de genoemde documenten. De bronnen staan in de PR-beschrijving.

| Part | Document | Resultaat |
|---|---|---|
| IPT012N08N5 (PG-HSOF-8-1) | Infineon footprinttekening; datasheet rev 2.1 / 2.3 | gate, source, pin 1 en drain-omtrek **kloppen**. Eén stap in de drainpad ligt 0,10 mm anders (3,7/2,8/1,5 vs KiCad 3,7/2,9/1,4): verwaarloosbaar. R_thJC 0,4, R_thJA 62 / 40 K/W (max, minimaal / 6 cm²) [D] |
| BVS-M-R0005-1.0 | Isabellenhütte, uitgave 24-01-2025 | pads 2,7 × 6,2 mm, spleet 5,6 mm: **klopt** (alleen voor de M-variant) |
| BH254V-10P | XFCN-tekening rev A1 (2024-07-19) | lichaam 20,35 × 8,9, gat Ø 1,02: **klopt**; 3 A per pin [D]. De sleufzijde t.o.v. pin 1 staat niet op de tekening: bij ontvangst controleren |
| B2412S-1WR3 | YLPTEC A2.1 (2024-07-19) | steek, pinout en gat Ø 1,0 **kloppen**; de pinrij-offset in het lichaam is tegenstrijdig getekend: **op het fysieke part controleren** |
| CA-IS3742LN | Chipanalog v1.05 | SOIC16-NB, 1,27 mm; kruip- en luchtweg 4 mm, basisisolatie [D] |
| Keystone 3568 | — | vervallen (geen zekering meer op de print) |
| Standaardbehuizingen (SOIC, TSSOP, SOT-23, LQFP-32, 0603/0805/1206, SMA/SMC) | KiCad-bibliotheek 10 (IPC-7351) | niet afzonderlijk nagemeten |

## 5. Blokkades, gescheiden naar stap
Fysieke validatie die pas met een prototype kan, blokkeert de bestelling **niet**.

Blokkerend vóór de bestelling, alle stappen: RA-001 R1, R2, R3, R4, R6, R8 en de controle R19.

### 5.1 PCB-fabricage
| # | Punt | Status |
|---|---|---|
| F-1 | Contour 50 × 107 mm en H1–H4 bevestigen (de klembehuizing volgt de print), **na de fysieke proefpas** (§8) | **V-1; verwachte bevinding J103/J105, §8** |
| F-2 | Koperdikte en opbouw kiezen bij de bestelling (claims gelden voor 1 oz buiten) | vraag V-2; geen technische blokkade |
| F-3 | Min. spoor 0,10 mm bij verjongingen tegen de JLCPCB-capaciteit van de gekozen opbouw | controle op de bestelpagina |

Er is geen technische blokkade voor de PCB-fabricage. Alleen de bevestiging F-1 is nodig.

### 5.2 Assemblage (JLCPCB PCBA)
| # | Punt | Status |
|---|---|---|
| A-1 | **CPL-rotaties** in de JLCPCB-preview controleren. KiCad- en JLCPCB-nulstanden verschillen per behuizing; let vooral op SOT-23(-5/-6), SOIC, TSSOP, LQFP, TOLL en diodes | bij bestelling |
| A-2 | Voorraad op het besteldatum: STM32C031K6T6 en TLV1704AIPWR waren laag (842 / 401, 12-12) | bij bestelling |
| A-3 | THT door JLCPCB of met de hand: PS401 (SIP-4), J301/J302 (IDC) | vraag V-3 |
| A-4 | Pinrij-offset B2412S [V] | op het fysieke part; geen blokkade (THT-gaten passen in beide gevallen) |
| A-5 | Handmontage Vincent: J101/J102 (bus of kabelschoen in M6-gat), J103–J106 (2,5 mm²), J201/J202 (bedrade NTC), J601 (SWD, DNP) | na levering |
| A-6 | DNP zonder part: D302/D303 (RS-485-TVS), D402 (AUX-TVS) — footprint gereserveerd (CA-40) | niet nodig voor de bestelling |

### 5.3 Onder spanning brengen
**Stap 1, alleen AUX 24 V (geen celstroom).** Voorwaarden:
- isolatiemeting SYS ↔ cel en cel ↔ CHASSIS;
- rails 12V_ISO, 3V3_ISO, 3V3A en 3V3_SYS meten, met 3V3_SYS bij TX/DE-vast (O-42);
- UVLO, heartbeat-timeout en fault-latch functioneel nagaan;
- gate default uit.

**Stap 2, celstroom tot 3 A met de RD6006 als bron** (topologietest ADR-0005). Voorwaarden:
- firmware met heartbeat en latch-clear;
- I_FAST-ringing bij uitschakelen bekijken (R-1);
- trip bij lage stroom karakteriseren.

**Stap 3, hoger dan 3 A en elke bron met grote kortsluitstroom (accu, HiCap)** blijft geblokkeerd tot:
- de **centrale hoofdzekering** er is en gecoördineerd is (vervangt de modulezekering, ADR-0004 #4-wijziging; O-06/O-29);
- de TVS-clamp bij foutstroom gekarakteriseerd is (O-39, strikte xfail);
- de FET-thermiek gemeten is (IR, O-35; zo nodig de CA-33-gap-pad);
- de NTC-part en de isolatie gekozen zijn (TS-SAFE-12);
- de vrijgavecriteria van `docs/design-freeze-criteria.md` zijn afgehandeld.

**Geen HiCap-hoogstroomtest vóór stap 3.**

## 6. Vragen aan Vincent (één overzicht)
Elke vraag heeft een voorgestelde standaardwaarde. Als je "ja" zegt op alle voorstellen, ligt de bestelling klaar.

| # | Vraag | Voorstel | Blokkeert |
|---|---|---|---|
| V-1 | Contour 50 × 107 mm en M3-gaten H1–H4 (§2) goed voor de klembehuizing? **Fysiek toetsen met de dummy (§8)** | ja, behalve J103/J105 (§8) | PCB-fabricage |
| V-2 | Koper 1 oz buiten (voldoet aan de claims) of 2 oz voor extra marge? | 1 oz; 2 oz alleen als JLCPCB het voor 4 lagen voordelig aanbiedt | — (keuze) |
| V-3 | PS401 en J301/J302 door JLCPCB (THT-assemblage) of zelf solderen? | zelf solderen: goedkoper en sneller voor 2 stuks | assemblage |
| V-4 | Aantallen: 5 PCB's (JLCPCB-minimum), waarvan 2 bestukt? | ja | bestelling |
| V-5 | Welke bedrade NTC heb je (10 kΩ, B-waarde) en welke isolatie (kous/kapton + gap pad)? | 10 kΩ epoxy-NTC met krimpkous; B-waarde naar de firmware | power-on stap 3 |
| V-6 | THT-pinnen steken onder de print uit, terwijl er maar 1–2 mm ruimte is: J301/J302, PS401, J101–J106. Uitsparing in de klembehuizing of pinnen ≤ 1 mm knippen? | uitsparingen in de klembehuizing onder J101–J106 en onder de headers | mechanisch, niet de bestelling |
| V-7 | Gap pad onder Q101/Q102 (CA-33): eerst zonder meten, en alleen plaatsen als de IR-meting dat vraagt? | ja (zoals HDA-002) | — |

## 7. Werkwijze en reproduceerbaarheid
```sh
python3 hardware/lc200/kicad/tools/generate.py           # schema, symbolen, footprints, BOM (deterministisch)
python3 hardware/lc200/kicad/tools/layout_rev_a.py       # plaatsing + contour + gaten + labels
python3 hardware/lc200/kicad/tools/copper_rev_a.py       # netclasses, pours, barrière, Kelvin, fanout, stitching
python3 hardware/lc200/kicad/tools/route_rev_a.py        # freerouting 2.5 (niet bit-reproduceerbaar)
python3 hardware/lc200/kicad/tools/fab_rev_a.py          # JLCPCB-pakket
python3 hardware/lc200/kicad/tools/mech_rev_a.py         # STL-proefpas (openscad + kicad-cli), §8
tools/check_all.sh                                       # pytest, ruff, generator, ERC, DRC + pariteit
```
Freerouting levert bij elke run een iets andere route op. De gecommitte `lc200.kicad_pcb` is daarom het artefact.
De controle gebeurt met DRC, schema-pariteit en `tests/test_pcb_rev_a.py`, niet met hergeneratie. Geometrische
constanten staan in `tools/rev_a_geometry.py` en worden gedeeld door de scripts en de tests.

## 8. Mechanische proefpas en bevinding V-1 (13-12-2026)
Opdracht van Vincent via PR #3: V-1 fysiek toetsen met een 1:1-dummy op de Bambu, zonder klembehuizing. Bestanden,
printinstructie en maatcontrole staan in `hardware/lc200/mech/lc200-rev-a-rc1/README.md`.

**Controles:**
- De gaten van de dummy zijn gelijk aan de Excellon-bestanden van het bestelpakket (`test_dummy_holes_equal_the_fab_drill_files`).
- De buitenmaten zijn 1:1.
- De `.scad`-bronnen zijn gelijk aan de generator.
- De afgeleide gatmaten van het paar volgen uit de metingen (`test_derived_lip_hole_pattern…`, verzoek uit het
  meetaddendum PR #2).

**Bevinding (analyse, door de proefpas te bevestigen):** J103/J105 (PWR_A ↔ RES_HI) liggen boven het weerstandslichaam.
- Onder de print is daar maar 1–2 mm ruimte.
- De RES_HI-draden komen uit onder het SYS-domein (y 9,5–22).
- Gevolg: de pads zijn niet bereikbaar zonder een draad over het profiel of onder het SYS-domein door.
- J104/J106 (RES_LO) liggen wel naast het lichaam.
- Strikte xfail: `test_resistor_wire_pads_are_reachable_beside_the_body`.

**Voorstel B (nog niet uitgevoerd, wacht op de proefpas):** het paar ~20 mm naar beneden schuiven.
- Lichaam van y 42 tot 102: de RES_HI-draden komen dan onder het PWR_A-eiland uit (y 29,5–42), waar J103/J105 al
  liggen. J105 schuift daarbij iets omhoog.
- J104/J106 verhuizen naar de onderrand.
- De print wordt ~117 mm lang.
- De vermogenstrap mag boven het lichaam blijven: dat zijn SMD-parts aan de bovenzijde.

Of dit klopt hangt af van wat de proefpas bevestigt: één draad per einde, in het midden van het profiel, ~12,5 mm lang
(ASSUME).

**Onderzijde:** dit is meer dan de aangenomen 1–2 mm vrije ruimte (`test_underside_protrusions_exceed_the_assumed_gap`).
De klembehuizing heeft daar openingen nodig (V-6). Wat er uitsteekt:

| Onderdeel | Uitsteek onder de print | Bron |
|---|---|---|
| IDC-pinnen | 1,4 mm | KiCad-model |
| PS401-pinnen | 3 mm | ASSUME, niet geknipt |
| Draadpads | keep-out 4 mm | voorstel |
| M6-moer | keep-out 6 mm | voorstel |
| NTC-kolommen | keep-out 6 mm | voorstel |

## 9. Kosten per print (indicatie, 13-12-2026)
**Bron:**
- `hardware/lc200/kicad/bom/lc200_prices_jlcpcb.csv`: momentopname van de JLCPCB-API (USD, staffelprijzen) voor de 46
  JLCPCB-posten.
- Berekening: `tools/bom_cost.py`, opnieuw ophalen met `--fetch`.
- Test: `test_cost_per_board_from_the_price_snapshot`.

De onderdelenprijzen komen uit de API. De bestelkosten zijn een **schatting** en moeten in de offerte van JLCPCB worden
gecontroleerd voordat er besteld wordt.

| Aantal | Onderdelen per print (API) | Totaal per print (schatting) |
|---|---|---|
| 2 | $15,01 | $71–94 |
| 10 | $12,91 | $26–31 |
| 20 | $12,35 | $20–23 |

**Schatting per bestelling** (vaste posten zijn onafhankelijk van het aantal):
- laadtoeslag voor 20 extended parts × ~$3 = ~$60, vast;
- opstart en stencil ~$10–25, vast;
- print met 4 lagen ~$20–70, afhankelijk van het aantal;
- soldeerpunten ~$0,5–1 per print;
- verzending inclusief btw ~$20–40.

**Niet inbegrepen:** onderdelen voor handmontage (NTC's, draad, M6) en invoerkosten boven de kleine-pakketgrens.

**Overwegingen:**
- Bij 2 prints is de helft van de prijs vaste kosten.
- Ongeveer 6 extended passieve onderdelen (LED's, BZT52, BAT54, SMAJ15A, polyfuse, 74LVC1G11) vervangen door basic parts
  scheelt ~$18 per bestelling.
- Advies: rev. A met **2** prints (§8: J103/J105). Het staffelvoordeel van 10–20 stuks pas bij rev. B, na kwalificatie.
- Geen bestelling zonder opdracht van Vincent.
