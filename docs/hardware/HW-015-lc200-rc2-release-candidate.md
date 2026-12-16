# HW-015 — LC200 RC2: release candidate voor de Final Design Review (16-12-2026)

Status: **kandidaat, geen vrijgave.** *(16-12: Final Pre-Order Review in HW-016, advies NO-GO: F-1 Samtec-footprint, F-2 SATA, F-3 2 oz-regels; A-4 t/m A-7 gesloten of herklasseerd.)* Opdracht van Vincent (15-12, nachtmandaat): het RC2-ontwerp zelfstandig afronden
richting fabricagevrijgave, binnen de vastgelegde architectuur. Dit document is de ingang voor de onafhankelijke Final
Design Review (FDR). Geen bestelling, geen merge, geen scope-uitbreiding, geen nieuwe architectuur. Dit document claimt
geen compliance en geen productierijpheid.

Kandidaatcommit: zie §9 (de commit die dit document en de gerouteerde printen bevat).

## 1. Leeswijzer
| § | Inhoud | Bron in de repo |
|---|---|---|
| 2 | Routing: werkwijze, plaatsing en resultaat (DRC, ERC, pariteit) | `layout_rc2_power.py`, `layout_rc2_ctrl.py`, `test_pcb_rc2_power.py` |
| 3 | Stroomcapaciteit: koper, vernauwingen, via-arrays | `copper_rc2.py`, `test_copper_rc2.py` |
| 4 | Design for Rework: beoordeling van de hele print | HW-008, HW-011, dit § |
| 5 | Productievoorbereiding: BOM, footprints, voorraad, fabricagepakket | `bom_rc2.py`, `fab_rc2.py`, `test_bom_rc2.py` |
| 6 | Afwijkingen van eerdere eisen | dit § |
| 7 | Bevindingen A/B/C/D en de orderstops met acties | dit § |
| 8 | Bewezen, aangenomen, nog fysiek te verifiëren | dit § |
| 9 | Reproductie en kandidaatcommit | dit § |

Klassen (opdracht Vincent): **A** orderstop · **B** herstelbaar via rework · **C** fysieke kwalificatie nodig ·
**D** toekomstige optimalisatie.

## 2. Routing
**Resultaat (16-12-2026): beide printen volledig gerouteerd.**

| Print | DRC (alle ernstniveaus) | Open verbindingen | Schematic-pariteit | ERC schema |
|---|---|---|---|---|
| Vermogensprint (4 lagen) | 0 | 0 | 0 | 0 fouten, 0 waarschuwingen |
| Controller (2 lagen) | 0 | 0 | 0 | 0 fouten, 0 waarschuwingen |

Bron: `kicad-cli pcb drc --schematic-parity --severity-all` en `kicad-cli sch erc --severity-all`, ook in
`tools/check_all.sh` (uitslag in `docs/sync/results/`).

**Werkwijze.** De generator legt eerst het kritieke koper vast. Daarna routeert freerouting de rest.
1. **Stroombanen beschermd.** Track-keep-outs (via's toegestaan) over:
   - PWR_A en PWR_B op B.Cu;
   - de pockets op In2/B;
   - de source-links op F.Cu;
   - de pockets en **ISO_GND_RS** op F.Cu, 1 mm van de rand (16-12 toegevoegd: freerouting sneed de retour naar
     RS101 pin 1 in tweeën).
2. **Voorgerouteerd en vergrendeld** (`preroute`):
   - de gate-trunk van U101-zijde naar Q101 en Q102 (F.Cu/In2, eigen corridor);
   - het **Kelvin-paar SHUNT_KP/KN compleet** van RS101 tot de filterweerstanden R201/R202 (16-12, `kelvin_pair`;
     eerder alleen tot boven de shunt, waarna SHUNT_KN in de meeste varianten open bleef);
   - de taps NT101–NT103, DZ101 en R103;
   - het snubberspoor C103 → R104.
3. **Freerouting** 30 passes, met de clearance tijdelijk 0,015 mm ruimer (`ROUTE_MARGIN`). Freerouting benadert
   afgeronde pads iets te krap (0,131–0,146 mm tegen 0,15 in KiCad). KiCad controleert daarna op de echte regel.
4. Daarna:
   - router-via's corrigeren;
   - vernauwingen verbreden;
   - het ISO_DGND-vlak laat gieten;
   - losse via's verwijderen.

**Plaatsing van de vermogensprint (opdracht Vincent 16-12).** Wat vast is gebleven:
- printmaat, montagegaten en vermogensaansluitingen;
- de interboard-interface (J701A/B) en 10 mm tussenruimte;
- de koelribreservering en de isolatiezones.

De plaatser was een gretige "dichtstbijzijnde vrije plek, grootste eerst". Bij ongeveer 75 % vulling van het signaalveld
gaf dat structurele congestie: onderdelen met een vaste partner kwamen pas aan de beurt als hun plek al vol was. Wat
er veranderd is:

| Wijziging | Waarom |
|---|---|
| Satellieten (ontkoppeling, gate- en serieweerstanden) direct na hun anker plaatsen. Volgorde: eerst Q101 (gate-lus), dan RS101 (Kelvin/INA), dan de rest | R107 belandde op (48, 61), ver van U101; gate-lus gaat voor |
| U401 (LDO) bij de 12V_ISO-ingang J701A.1; R407 → FB401 → C405/C406 als één keten erachter | 12V_ISO liep als ketting over het hele veld; C406 had geen aantrekkingspunt en lag aan de rand |
| NTC-filters R231/R233/R235 + C230–C232 bij hun ADC-pin op J701B | ADC-lijnen liepen tot 36 mm over de print; C232 lag in het vermogensgebied |
| TH201 boven de Q101-source (zie §6) | De plek tussen Q101 en Q102 is op alle lagen ingesloten door vermogenskoper: geen ISO_AGND-via mogelijk |
| Geen testpads in de pockets | TP401 (12V_ISO) zat in ISO_GND_RS, ingesloten door de keep-out: 12V_ISO routeerde dan helemaal niet |
| Extra afstand tussen courtyards `PACK_MARGIN` 0,375 mm | Routeerruimte. Vanaf 0,5 mm past niet alles meer |

**Verloop (open verbindingen na freerouting, zonder nabewerking):**

| Stand | Open |
|---|---|
| Herstelpunt R18 (commit 630f4b5): oude plaatsing + tweede pass + eigen maze-router | 18 |
| Oude plaatsing, marge 0,1 / 0,4 | 26 / 15 |
| + satellietvolgorde | 11 |
| + U401 bij de ingang | 2 |
| + alle wijzigingen hierboven, sweep marge 0,30–0,39 × `ROUTE_MARGIN` 0,01–0,05 | 0–14 |
| **Gekozen: 0,375 / 0,015** | **0** |

**Let op voor de review.** Freerouting is deterministisch: dezelfde invoer geeft hetzelfde bord, gecontroleerd door de
generator in de repo opnieuw te draaien (§9). Freerouting is wel chaotisch in kleine parameterwijzigingen. De buren
van het gekozen punt laten 1–10 verbindingen open. Het gekozen punt is dus een selectie uit een sweep, geen marge. Een
wijziging aan de plaatsing of de netlijst kan opnieuw open verbindingen geven. Dan opnieuw sweepen, geen eigen router.
De eigen maze-router (`maze_rc2.py`) is op verzoek van Vincent gestopt en uit de kandidaat gehaald. Hij staat nog in
herstelpunt 630f4b5.

**Kritieke netten (gemeten op het gerouteerde bord):**

| Net | Spoorlengte | Via's | Opmerking |
|---|---|---|---|
| SHUNT_KP / SHUNT_KN | 16,0 / 17,2 mm | 0 / 0 | vergrendeld, parallel, F.Cu |
| GATE | 61 mm | 5 | gezamenlijke trunk naar Q101 en Q102, plus R103, DZ101 en TP101 aan de rand (stack-testpad) |
| GATE_H / GATE_L | 16,3 / 13,7 mm | 2 / 2 | U101 → R101/R102; de router maakt een omweg (afstand 5–6 mm). Meten: C-8 |
| ISO_DRV_GND | 34 mm | 1 | driver-retour naar het sterpunt NT104 |

## 3. Stroomcapaciteit van het koper (RA-002 M4)
Model: IPC-2221, ΔT = 20 K (ASSUME), k = 0,048 buiten en 0,024 binnen. De breedtes worden **gemeten op de gevulde
zones van de gerouteerde print**: `copper_rc2.necks` snijdt elke vernauwing met een lijn en telt alleen het koper van
het juiste net (even-oneven op de gevulde polygonen, dus gaten en doorsnijdingen door sporen tellen niet mee).
Parallelle paden tellen op. Stroom: 28 A per cel (REQ), 60 % over één draadpaar waar de stroom zich verdeelt
(`WIRE_SHARE`, ASSUME).

Gemeten op de gerouteerde vermogensprint (16-12-2026, `copper_rc2.py`):

| Vernauwing | Stroom | Breedte per laag (mm) | 1 oz / 0,5 oz | 2 oz / 1 oz |
|---|---|---|---|---|
| PWR_A band (J103 → kolom) | 16,8 A | In2 6,0 · B 6,0 | 15,5 A **te krap** | 25,6 A ok |
| PWR_A kolom (→ J101) | 28,0 A | In2 1,0 · B 12,0 | 20,6 A **te krap** | 34,1 A ok |
| PWR_B pocket → J102 | 28,0 A | In2 22,5 · B 23,4 · F 3,5 | 49,4 A ok | 81,6 A ok |
| ISO_GND source-link (Q101 → RS101) | 28,0 A | 4 × 4,8 | 26,4 A **te krap** | 43,6 A ok |
| SRC_B source-link (RS101 → Q102) | 28,0 A | F 10,8 · In1 10,8 | 23,8 A **te krap** | 39,3 A ok |
| RES_LO pocket (Q101 → strip / J107) | 28,0 A | 4 × 11,4 | 49,3 A ok | 81,6 A ok |
| RES_LO strip (→ J104/J106) | 16,8 A | 4 × 7,0 | 34,8 A ok | 57,5 A ok |

Via-arrays: PWR_B 8 × 0,4 mm, 130 µΩ, 102 mW bij 28 A. RES_LO 34 × 0,4 mm, 31 µΩ, 24 mW.

De kleinste marge bij 2 oz / 1 oz zit in de PWR_A-kolom: 34,1 A tegen 28 A (+22 %). Op In2 is van PWR_A daar
nog 1 mm over: de signalen snijden die laag. De stroom loopt in het model dus vrijwel helemaal over B.Cu (12 mm).
Dat is bewust zo: de keep-out ligt alleen op B.Cu (§2), In2 is voor signalen.

**Koperopbouw.** Met 1 oz buiten / 0,5 oz binnen (de JLCPCB-standaard voor 4 lagen) zijn vier vernauwingen te krap
(`test_default_stack_is_insufficient`). Met **2 oz buiten / 1 oz binnen** is alles in orde. Dit is een voorstel
(`STACK = "2oz/1oz"`, PROPOSED). Beschikbaarheid en meerprijs van deze opbouw bij JLCPCB zijn **VERIFY** en een besluit
van Vincent (orderstop A-3).

**Wat dit model niet zegt.** IPC-2221 is een vuistregel voor een enkel spoor in stilstaande lucht. De print hangt boven
een koellichaam met luchtkanaal (HW-014 §5), de FET's (1,57 W elk) en de shunt warmen het koper lokaal op. De
temperatuur van de stroombaan is daarom een kwalificatiemeting (C-1, O-35), geen rekenresultaat.

## 4. Design for Rework: beoordeling
HW-008 legt de regels vast, HW-011 de implementatie per blok (§3) en de compliancematrix D1–D23 (§4, getest in
`test_hw011_matrix.py`). Hier de beoordeling van de **gerouteerde** print op de zeven punten van de opdracht.

| Punt | Beoordeling | Voorzieningen | Restrisico |
|---|---|---|---|
| Functieblokken isoleren | Alle zes blokken zijn apart te scheiden zonder snijden (HW-011 §3). Driver: R105/R106/R107. Trip-keten: R520–R527. Voedingen: R407/R408. Meting: R206. | 17 scheidingspunten (HW-008 §5) | VREF heeft geen 0 Ω (bewuste afwijking, HW-011 §1) |
| Signalen onderbreken en omleggen | Elke MCU-lijn heeft een serieweerstand aan de vermogensprintzijde (R3); een bodgedraad gaat van het pad van de weerstand naar een testpad. Reserve-I/O J603 op de controller. | R520–R527, J603, 39 testpads | Sporen op In2 zijn niet bereikbaar: zie de laatste rij |
| Kritieke onderdelen vervangen | Q101/Q102 (HSOF-8) en RS101 liggen op massief koper. Hete lucht met voorverwarming is nodig. U101, U201–U203, U501–U503 zijn SOT-23/SOIC/TSSOP: standaard rework. | Geen via-in-pad (gemeten op beide printen, §5.2) | Klasse 1 (HW-008 §2): koper en via's onder de FET's zijn niet herstelbaar |
| Passieven toevoegen | DNP-footprints: snubber R104/C103 (D4, nu met een vast spoor C103.1 → R104.2), /CLR-RC C527 (D6), POR-preset D502/R529/C509 (D23), NTC TH601 (D19), 78xx-module U403 (D17) | 6 DNP-groepen | — |
| Vermogenskoper versterken | De stroombanen liggen binnen keep-outs (`current_paths`): geen signaalsporen door PWR_A/PWR_B op B.Cu, niet door de pockets op In2/B. De B.Mask-vensters CA-33 onder Q101/Q102 laten blank koper vrij (thermisch pad, of verdikken met soldeer/koperband). | CA-33-vensters, keep-outs | Soldeer op de vensters verandert de hoogte van het thermische pad: alleen na meting |
| Bereikbaarheid van testpunten | **Op de werkbank:** alle 39 testpads, 26 op de vermogensprint en 13 op de controller (HW-011 §2). **In de stack (RA-002 M7):** zes testpads aan de onderzijde, ≤ 3 mm van een lange rand, zijwaarts te prikken via het open luchtkanaal (HW-014 §5): TP101 `GATE`, TP106 `ISO_DRV_GND`, TP201 `I_FAST`, TP405 `ISO_AGND`, TP501 `OC_N`, TP510 `GATE_CMD`. V_DS(Q101) meet je tussen toren L (RES_LO) en TP106. | `test_stack_test_pads_are_reachable_from_the_long_sides` | Afwijking van RA-002 ("bovenop", §6). Prikbaarheid in de stack is C-4 |
| Fouten in binnenlagen herstellen | In1 is alleen het ISO_AGND-vlak (LT_POWER, geen sporen). Een fout in In1 is een kortsluiting naar het vlak: niet herstelbaar, wel meetbaar via TP405. In2 draagt signalen. Een onderbroken In2-spoor is te overbruggen tussen de twee via's of pads aan de uiteinden, met een draad aan de buitenkant. Elk In2-spoor eindigt op een via of pad aan de buitenkant (geen blinde of begraven via's). | Doorgaande via's 0,5/0,25 | Een kortsluiting tussen twee In2-sporen is niet herstelbaar: kans klein (0,15 mm ontwerpregel, JLCPCB-minimum 0,09, VERIFY) |

**Toegevoegd in deze ronde (zonder architectuurwijziging):**
- zes testpads in de stack (M7, hierboven);
- vaste spoorverbinding van de DNP-snubber: alleen nog plaatsen, geen bodge (D4);
- een via naar de binnenlagen bij elke tap waar het F.Cu-koper wordt afgesneden (R103.2 naar ISO_GND);
- een koperring van r 3,25 mm rond de controllergaten (RA-002 m7, §6).

## 5. Productievoorbereiding
### 5.1 BOM, voorraad, footprints
`bom_rc2.py --fetch` haalt per BOM-regel de JLCPCB-gegevens op (API, alleen LCSC-nummers). De snapshot staat in
`kicad-rc2/<print>/bom/*_stock_jlcpcb.csv` (16-12-2026). De tests werken offline op die snapshot (`test_bom_rc2.py`):

| Controle | Resultaat 16-12 | Test |
|---|---|---|
| Elk LCSC-nummer bestaat | 35 (vermogensprint) + 24 (controller) regels, alle gevonden | `test_every_lcsc_line_is_in_the_snapshot_and_found` |
| Voorraad ≥ 2 × 15 sets (`MARGIN`, ASSUME) | geen tekort. Het krapst: TLV1704AIPWR 277 (nodig 30), STM32C031K6T6 815 (30), BVS-M-R0005-1.0 2407 (30), IPT012N08N5 2170 (60) | `test_stock_covers_15_sets_twice` |
| JLCPCB-model = MPN in de BOM | alle regels | `test_jlcpcb_model_and_package_match_the_bom_mpn_and_footprint` |
| JLCPCB-behuizing past bij de footprint | alle SMD-regels. J601 (PZ1.27) en PS401 (SIP-4) alleen op tekening (HW-011 §5) | idem |
| Onderdelen zonder LCSC-nummer | J101–J107, J201/J202, J701A/B, J702A/B, J303: handmontage, keuze of footprint open (§7) | `test_parts_without_lcsc_are_the_known_hand_parts` |

Voorraad verandert dagelijks: opnieuw ophalen vlak voor een bestelling.

**Polariteit en pinout.** De pinout van de vermogens- en isolatieonderdelen is in RC1 tegen de fabrikantdocumenten
gecontroleerd (HW-007 §4.1: IPT012N08N5, BVS-M, B2412S, CA-IS3742LN). De nieuwe RC2-onderdelen (TLV1704, SN74LVC1G74,
74LVC1G11, INA181, TLV9064, UCC27511, SP3485, TPS709, STM32C031) gebruiken de KiCad-bibliotheeksymbolen en
-footprints (IPC-7351). De netlijst is gelijk aan de layout (pariteit in de DRC). Een onafhankelijke controle van
pin 1 en de pinfunctie per IC tegen de datasheet is een **FDR-punt** (§7, A-7).

### 5.2 Fabricagepakket (voorlopig)
`fab_rc2.py` schrijft per print naar `hardware/lc200/kicad-rc2/fab/<print>/`:
- Gerbers en boorbestanden (zip);
- JLCPCB-BOM en CPL;
- assemblagetekeningen voor boven- en onderkant.

Het script stopt als de BOM en de CPL niet dezelfde referenties hebben (min de handgesoldeerde onderdelen).

**Kandidaatpakket (16-12-2026), gemaakt na volledige routing en schone DRC/ERC:**

| Print | Gerber-zip | Machinaal geplaatst (BOM = CPL) | Handmontage |
|---|---|---|---|
| Vermogensprint | `fab/power/lc200-rc2-power_gerber.zip`: F/In1/In2/B-Cu, maskers, pasta, zeefdruk, Edge.Cuts, PTH + NPTH, boorkaarten, job-bestand | 91 | 11 |
| Controller | `fab/controller/lc200-rc2-controller_gerber.zip`: F/B-Cu, maskers, pasta, zeefdruk, Edge.Cuts, PTH + NPTH, boorkaarten, job-bestand | 37 | 4 |

Per print verder: `*_bom_jlcpcb.csv`, `*_cpl_jlcpcb.csv`, `*_bom_full.csv` en assemblagetekeningen voor boven- en
onderkant (pdf). Via-in-pad: geen, op beide printen (337 en 99 via's, gemeten met pcbnew HitTest).

Het pakket is een **kandidaat voor de FDR, geen bestelling.** Een bestelling wacht op het oplossen van de orderstops
(§7.1) en het akkoord van Vincent.

**Fabricageregels (JLCPCB, VERIFY bij de offerte):**

| Regel | Ontwerp | Opmerking |
|---|---|---|
| Via | 0,5 / 0,25 mm (vermogensprint), 0,6 / 0,3 (controller) | RA-002 m9 |
| Koper tot rand | 0,5 mm | RA-002 m9; pours 0,6 |
| Spoor / afstand | 0,2 / 0,15 mm (signalen) | |
| Koperopbouw | 2 oz buiten / 1 oz binnen voorgesteld | A-3 |
| Dikte | 1,6 mm | stack-maat (HW-014) |

## 6. Afwijkingen van eerdere eisen
| Eis | Afwijking | Reden | Risico |
|---|---|---|---|
| RA-002 M7: testpads "bovenop" | onderzijde, ≤ 3 mm van de lange rand | De bovenkant ligt 10 mm onder de controller. Het luchtkanaal onder de print is langs beide lange zijden open (HW-014 §5) | Prikbaarheid fysiek controleren (C-4) |
| RA-002 m7: koperring 4 mm rond de controllergaten | **r 3,25 mm** = M3-cilinderkop r 2,75 + 0,5 | Met r 4 plaatst de controller niet meer (D402 vindt geen plek); de afstandhouders zijn van nylon | Geen elektrisch risico (nylon); marge tot een metalen kop 0,5 mm |
| RA-002 M2: freesgleuf tussen PS401 pin 2 en 3 | niet gedaan | De koperafstand tussen de pads is 0,75 mm; een gleuf is minstens ~1 mm breed (JLCPCB, VERIFY) | Functionele isolatie < 100 V (ADR-0002); geen orderstop (RA-002) |
| Signaalspoor 0,25 mm | 0,2 mm | Routeerruimte in het dichte signaalveld | Geen (mA-signalen) |
| Supply-spoor 0,4 mm | 0,3 mm | idem | 12V_ISO < 0,1 A (PS401 1 W) |
| TH201 "bij de FET's" (lc200_design, DNP) | boven de Q101-source, ~13 mm van de pinnen, boven het ISO_AGND-vlak | De plek tussen Q101 en Q102 is op alle lagen ingesloten door vermogenskoper (ISO_GND, SRC_B, pockets, gate-corridor): geen ISO_AGND-aansluiting mogelijk (open in R18). De gate driver gaat voor | Zwakkere thermische koppeling (C-9); alleen relevant als TH201 bestukt wordt |
| — (plaatsing was vrij) | U401 (LDO 12V_ISO → 3V3) bij J701A.1 in plaats van midden in het veld | 12V_ISO liep over het hele signaalveld en routeerde niet | Geen: zelfde schema, kortere 12V-lus |

## 7. Bevindingen en orderstops
### 7.1 Orderstops (klasse A), met concrete actie
Een orderstop blokkeert de PCB-bestelling. Fysieke validatie die pas met een prototype kan, blokkeert de bestelling
niet (HW-007 §5).

| # | Bevinding | Actie | Wie |
|---|---|---|---|
| A-1 | **Samtec-footprints J701A/B, J702A/B** zijn nog generieke 2,54 mm-headers (HW-012). Insteekdiepte BCS-`PE-BE`, staartlengte TSW en pin-1-oriëntatie zijn VERIFY. | Footprint en maten uit de Samtec-tekening (vertrouwelijk, niet in de repo) overnemen; daarna `stack_study` en de STL's bijwerken. | Claude na aanlevering van de tekening, check door Vincent |
| A-2 | **SATA J303** is een placeholder (RA-002 M9, HW-011 §5). | Onderdeel kiezen, daarna de footprint en de breedte ≤ 42 mm controleren. | Vincent (keuze), Claude (footprint) |
| A-3 | **Koperopbouw 2 oz / 1 oz** is nodig voor 28 A (§3). De JLCPCB-standaard (1 oz / 0,5 oz) is onvoldoende. | Beschikbaarheid en meerprijs bij JLCPCB opvragen. Besluit: 2/1 oz, of de stroom per module verlagen. | Vincent |
| A-4 | **Banaanbus en brug (O-21):** part ≥ 30 A met geleidende kraag nog niet gekozen; J101/J102/J107 hebben een M6-pad zonder definitief onderdeel. | Part kiezen, datasheet, footprint en kraagmaat controleren (HW-013 §4b). | Vincent |
| A-5 | **Releasepoort connectorfootprints (HW-011 §5):** J601, PS401 en U403 nog niet tegen tekening of fysiek onderdeel gemeten. | Met schuifmaat of tekening; per rij vastleggen in HW-011 §5. | Vincent (meting), Claude (vastleggen) |
| A-6 | **PS401-hoogte** (12 mm ASSUME) bepaalt de stackhoogte (HW-014). | Fysiek meten; als lager: winst, geen wijziging. | Vincent |
| A-7 | **Pin 1 / pinfunctie per IC** tegen de datasheet (onafhankelijke controle) voor de RC2-IC's die niet in HW-007 §4.1 staan. | FDR-punt: lijst in §5.1. | FDR |

**Gesloten in deze ronde:** de routing van de vermogensprint (was de laatste blokkade voor een kandidaatpakket):
volledig gerouteerd, DRC/pariteit 0/0/0 (§2).

### 7.2 Herstelbaar via rework (klasse B)
| # | Bevinding | Herstelpad |
|---|---|---|
| B-1 | R527 standaard 0 Ω: een vastzittende /CLR herstart elke trip (RA-002 m1). | C527 plaatsen (DNP-optie, HW-011 D6). Besluit Vincent: software-reset blijft. |
| B-2 | Snubber over D101 niet bestukt (O-39). | R104/C103 plaatsen; het spoor ligt er al (§4). |
| B-3 | M6-bouten J101/J102 onbereikbaar na montage van de controller (RA-002 M6). | Bouten monteren vóór de controller (montagevolgorde). |
| B-4 | Lipschroeven passen niet door de toeganggaten (RA-002 M8). | Vooraf plaatsen, verliesvrij. |
| B-5 | Platform en eindwand van de beugel raken de draadpads (RA-002 m5). | Uitsparing in de beugel, geen printwijziging. |
| B-6 | POR-preset van de latch (RA-002/HW-011 D23). | D502/R529/C509 plaatsen na meting van de tripvertraging. |
| B-7 | LDO-keten R403–R406 thermisch (R4). | DNP 78xx-module U403 (D17). |

### 7.3 Fysieke kwalificatie nodig (klasse C)
| # | Wat | Waarom niet uit de rekening | Plan |
|---|---|---|---|
| C-1 | Temperatuur van koper, FET's en shunt bij 28 A continu | IPC-2221 is een vuistregel; de FET's (1,57 W) en de luchtstroom bepalen het (§3, O-35) | IR-meting op de eerste twee sets, in- en uitgaande lucht (HW-014 §7) |
| C-2 | Polyfuse F401 bij temperatuur (RA-002 m4) | derating boven de weerstanden onbekend | temperatuur meten; wisselen kan |
| C-3 | Afstand tussen modules, kale draadtoppen (RA-002 m10) | mechanische opstelling | passen op het koellichaam |
| C-4 | Prikbaarheid van de zes stack-testpads (§4, §6) | toegang via het luchtkanaal | met de STL-mock-up en een testpen |
| C-5 | TVS-clamp bij foutstroom (O-39) | V_C boven 35,7 A onbekend | pulsmeting bij beperkte stroom |
| C-6 | Samtec-pinlengte, M6-draad in de toren, isolatieafstand cel ↔ CHASSIS (HW-014 §7) | maten VERIFY | proefpassing met echte onderdelen |
| C-7 | Pulsbestendigheid van bus en brug (HW-013 §6) | hangt af van het part (A-4) | kwalificatiematrix HW-013 §6 |
| C-8 | Gate-ringing en schakelflanken Q101/Q102 | GATE_H/GATE_L zijn 16 / 14 mm met 2 via's (omweg van de router, §2); de lusinductie is niet gesimuleerd | scoop op TP104/TP105 en TP101 tegen TP106 bij het schakelen; zo nodig R101/R102 verhogen (rework) |
| C-9 | Thermische koppeling van TH201 (DNP) aan de FET's | TH201 ligt ~13 mm van de Q101-source (§6), boven het ISO_AGND-vlak | alleen als TH201 bestukt wordt: vergelijken met een IR-meting op Q101 |

### 7.4 Toekomstige optimalisatie (klasse D)
| # | Wat |
|---|---|
| D-1 | Freesgleuf bij PS401 pin 2/3 (RA-002 M2) past niet tussen de pads (§6); bij een volgende revisie een SIP-module met grotere steek. |
| D-2 | Routeermarge: het gekozen punt is een selectie uit een sweep (§2). Een 6-laagsprint of minder onderdelen in het signaalveld maakt de routing robuust tegen kleine wijzigingen. |
| D-3 | Koperring 4 mm op de controller (RA-002 m7) bij een volgende herplaatsing. |
| D-4 | IPC-2152 in plaats van IPC-2221, met de echte stack-up en de luchtstroom. |
| D-5 | Hardware-overtemperatuurtrip (RA-002 E3): buiten scope (besluit Vincent). |

## 8. Bewezen, aangenomen, nog fysiek te verifiëren
| Bewezen (test of tool in de repo) | Aangenomen (ASSUME, PROPOSED, VERIFY) | Fysiek te verifiëren |
|---|---|---|
| Beide printen volledig gerouteerd: DRC (alle ernstniveaus), open verbindingen en schematic-pariteit 0/0/0; ERC van beide schema's 0 (§2; `tools/check_all.sh`) | ΔT 20 K, `WIRE_SHARE` 0,6, viaplating 20 µm (§3) | koper- en FET-temperatuur bij 28 A (C-1) |
| Koperbreedtes van de stroombanen op de gevulde zones, capaciteit volgens IPC-2221 (`test_copper_rc2.py`) | koperopbouw 2 oz / 1 oz (A-3) | prikbaarheid van de stack-testpads (C-4) |
| Overlap van gelijknamige vermogenszones, zodat de vulling niet onderbreekt (`test_same_net_power_zones_overlap`) | JLCPCB-regels: via 0,5/0,25, spoor 0,2/0,15, rand 0,5 (§5.2) | maten van Samtec, SATA, PS401, bus en brug (A-1, A-2, A-4–A-6) |
| Zes testpads in de stack aan de lange zijden (`test_stack_test_pads_…`) | voorraad blijft ≥ 2 × 15 sets tot de bestelling (`MARGIN`) | TVS-clamp, polyfuse (C-2, C-5) |
| BOM: LCSC-nummers, voorraad 16-12, model en behuizing tegen de footprint (`test_bom_rc2.py`) | pinout van de RC2-IC's uit de KiCad-bibliotheek (A-7) | afstand tussen modules, isolatie naar CHASSIS (C-3, C-6) |
| BOM = CPL per print (`fab_rc2.py` stopt anders) | PS401 12 mm hoog (A-6) | |
| DfR-matrix D1–D23 (`test_hw011_matrix.py`), HW-008-regels (`test_rc2_dfr.py`) | | |
| Stack, koelreservering, STL-actualiteit (`test_stack_study.py`, `test_stl_rc2.py`) | | |
| Plaatsingsregels: gate driver bij de Q101-gate, Kelvin-paar vergrendeld tot R201/R202, TH201 boven ISO_AGND, NTC-filters bij J701B, geen testpads in de pockets (`test_pcb_rc2_power.py`) | routeerbaarheid na een wijziging (sweep-selectie, §2, D-2) | gate-ringing (C-8), TH201-koppeling (C-9) |
| Geen via-in-pad op beide printen (gemeten met pcbnew, §5.2; nog geen test in de uv-omgeving, pcbnew ontbreekt daar) | | |

## 9. Reproductie en kandidaatcommit
Alles volgt uit de bronnen in de repo (systeem-python met pcbnew, KiCad 9, freerouting 2.5.0):

```sh
/usr/bin/python3 hardware/lc200/kicad/tools/layout_rc2_power.py 30   # plaatsen, voorrouteren, freerouting, gieten
/usr/bin/python3 hardware/lc200/kicad/tools/layout_rc2_ctrl.py       # controller
/usr/bin/python3 hardware/lc200/kicad/tools/copper_rc2.py            # §3
/usr/bin/python3 hardware/lc200/kicad/tools/fab_rc2.py               # §5.2, naar kicad-rc2/fab/
/usr/bin/python3 hardware/lc200/kicad/tools/stl_rc2.py               # STL-set + MANIFEST
tools/check_all.sh                                                   # ruff, pytest, DRC/pariteit, ERC
```

De vermogensprint is op 16-12 zo opnieuw gegenereerd in de repo, met hetzelfde resultaat als de sweep (0/0/0).
Parameters: `PACK_MARGIN = 0.375` en `ROUTE_MARGIN = 0.015` in `layout_rc2_power.py`.

**Kandidaatcommit:** de commit "Check results for …" die volgt op de broncommit van deze kandidaat. Die commit bevat de
printen, het fabricagepakket, de STL-set en de controle-uitslag. De exacte hash staat in `HANDOVER.md` (stand 16-12).
Herstelpunten: 630f4b5 (R18, 18 open, oude plaatsing).
