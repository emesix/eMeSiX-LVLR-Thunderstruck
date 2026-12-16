# HW-014 — LC200 RC2: stackhoogte en koelreservering na de proefpassing (15-12-2026)

Status: **vastgesteld: GO van Vincent op 15-12 voor 10 mm (§7)**. Opdracht van de gebruiker op 15-12, na de fysieke proefpassing. Dit is een mechanische
en thermische optimalisatie. De elektrische architectuur verandert niet: geen nieuwe functies, geen extra
beveiligingen, geen andere printverdeling (ADR-0015 blijft). Geen bestelling, geen merge. De tussenruimte van 20 mm
(Vincent 14-12, HW-013 §4b) vervalt als bindende ontwerpmaat. De nieuwe waarde van 10 mm is op 15-12 vastgesteld (§7).

Rekenwerk:
- `stack_study.py`: hoogtebudget, ondergrenzen van de tussenruimte, TSW-pinlengte;
- `config_modes.py`: M6-schroefdraad in de toren;
- `bracket_rc2.py`: luchtramen, doorstroomoppervlakken;
- `stl_rc2.py`: koelreservering, STL's.

Tests: `test_stack_study.py`, `test_config_modes.py`, `test_bracket_rc2.py`, `test_stl_rc2.py`.

## 1. Proefpassing en het verschil 60,5 ↔ 62,93 mm
Drie mock-ups (`print_mockup-board-stack`, tussenruimte 20 mm) zijn op het GoodWe-koellichaam geplaatst. De gemeten
hoogte is **62,93 mm (MEASURED)**, met de schuifmaat van het koellichaamvlak tot de bovenkant van het PS401-blok. De
beschikbare hoogte is 70 mm. Dat is te krap.

Het verschil komt uit drie bronnen (`test_fit_check_explains_the_measured_height`):

| Bijdrage | mm | Verklaring |
|---|---|---|
| Rekenwaarde tot 15-12 | 60,5 | profiel 15 + 12,3 + print 1,6 + 20 + print 1,6 + **SATA-stekker 10** |
| Fout in het budget | +2,0 | PS401 (12 mm, ASSUME) is hoger dan de SATA-stekker, maar werd niet meegeteld. De mock-up eindigt op het PS401-blok: nominaal **62,5** |
| Voorspanning van het plafond | +0,2 | `CEIL_PRELOAD`: het klemplafond is 0,2 mm te laag getekend en komt pas op maat als de flensschroeven zijn aangedraaid. De mock-up lag los |
| Rest | +0,23 | FDM-tolerantie van drie gestapelde printdelen (frame, print, controller met support) |

De mock-up mist alleen onderdelen die niet hoger komen dan PS401: torens, buskragen (5 mm boven de controller),
BCS-lichamen (7,37), SATA-stekker (10). Alleen de stapelstift van de brug steekt erboven uit, en die gaat bewust door
het patchpaneel (HW-013 §8). `stack_study.stack_height()` telt nu het hoogste deel op de controller
(`ABOVE_CONTROLLER`).

## 2. Doel en uitkomst
Het doel is een nominale modulehoogte van ongeveer 50 mm, zonder extra koeling (REQ, gebruiker 15-12).

**Voorstel: tussenruimte 10 mm.** Het budget (`test_rc2_stack_height_after_the_fit_check`):

| Laag | Hoogte (mm) | Bron |
|---|---|---|
| Weerstandsprofiel | 15,0 | MEASURED |
| Ruimte onder de vermogensprint (klem, plafond, hals, platform) | 12,3 | ongewijzigd, nu ook luchtkanaal (§5) |
| Vermogensprint | 1,6 | |
| **Tussenruimte** | **10,0** | was 20,0 |
| Controller | 1,6 | |
| PS401 (hoogste deel) | 12,0 | ASSUME, geen datasheetwaarde in de repo |
| **Totaal / marge tot het deksel** | **52,5 / 17,5** | was 62,5 / 7,5 |

- **Wat bepaalt de 52,5:** PS401. Is het gekozen onderdeel 10 mm of lager, dan wordt het totaal 50,5 mm.
- **De rest van de bovenkant:** SATA met stekker 50,5; BCS 47,87; buskraag 45,5.
- **Brug:** de balk komt op 45,5 + 6 mm. De stapelstift steekt door het patchpaneel.
- **Lagere stack:** wordt de tussenruimte 8 mm, dan wordt de stack 2 mm lager, maar de toren heeft dan te weinig schroefdraad (§3). Een andere route is een lager PS401.

**Boven de FET's.** Sinds RC2 zijn beide printen 50 × 82,5 mm, dus de controller ligt **boven** Q101 en Q102.
HW-010 en HW-013 noemden "38,8 mm vrij met de controller naast de FET's". Dat gold niet meer. Nu is de vrije ruimte
10 − 2,3 = **7,7 mm** (`free_above_fets`). Voor de TOLL maakt dat weinig uit. Die koelt via de onderkant: de
bovenkant is moldmassa, zonder gegeven R_th (HW-009 §9a). De koelreservering ligt daarom onder de vermogensprint (§4).

## 3. Ondergrens van de tussenruimte en de standaarddelen
De ondergrenzen staan in `gap_limits` en `test_gap_is_the_smallest_standard_length_that_works`.

| Grens | mm | Afleiding |
|---|---|---|
| Onderdelen | 4,71 | RS101 3,0 (ASSUME, hoogste op de vermogensprint) + onderkant controller 0,71 (KiCad-modellen) + 1,0 marge |
| Isolatie | 5,75 | 1,75 (hoogste deel onder de SYS-kant van de controller) + 4,0 lucht (BARRIER_GAP, conservatief toegepast) |
| **M6-schroefdraad in de toren** | **8,5** | 2 × 4 mm schroefdraad (ASSUME, 4 gangen bij spoed 1,0) + 0,5 vrij tussen boutpunt en busstift |

`test_parts_in_the_gap_match_the_stack_budget` controleert de onderdelenhoogtes in de STL's.

**Gekozen: 10 mm**, de kleinste standaardlengte boven 8,5 (`STANDARD_LENGTHS`, ASSUME: leverancier VERIFY).

**Waarom niet 8 mm.** In een doorgetapte F/F-toren van 8 mm blijft per kant 3,75 mm schroefdraad over. Bij 10 mm is
dat 4,75 mm (`test_short_tower_keeps_enough_m6_thread`). De toren draagt de volle stroom via de kopvlakken. De
contactdruk komt uit de schroefdraad, dus daar wordt niet op bespaard. 8 mm kan alleen met een andere toren
(bijvoorbeeld M/F met moer onder de print). Daarvoor is de kom van toren L in het platform te ondiep (6 mm platform).

**Standaarddelen (VOORLOPIG):**
- **M6-vermogenstoren:** messing zeskant 10 SW × **10 mm**, F/F doorgetapt (ASSUME), weerstand ~12 µΩ
  (`test_tower_drops_little`);
- **M3-afstandhouders:** zeskant 5,5 SW × **10 mm** F/F (ASSUME);
- **Samtec TSW (doorsteekpinnen naar de BCS):** nodig is een post-lengte C van **15,91 mm** voor dezelfde 6,85 mm
  insteek als in het geaccepteerde 20 mm-ontwerp. Het toegestane venster is **13,56–15,93 mm**: ≥ 4,0 mm insteek
  (ASSUME, VERIFY BCS-print) bij +0,5 mm stapeling, en de punt niet boven de bus uit bij −0,5 mm
  (`test_bottom_entry_pins_reach_into_the_socket`).
  - Geen van de drie lead styles in de repo past (−19 = 20,83). **De lead style moet uit de TSW-print gekozen
    worden.** Die is vertrouwelijk en staat lokaal, dus VERIFY.
  - De doorbuiging van de pinpunt daalt van 0,905 naar 0,556 mm.
- **BCS:** ongewijzigd.

**Tolerantie.** ±0,5 mm stapeling geeft een insteek van 6,35–7,35 mm in een buslichaam van 7,37 mm. Net als bij 20 mm
moet de tussenruimte dus uit de metalen torens en afstandhouders komen, niet uit printdelen.

**Gevolgen:**
- de printen veranderen niet: geen positie, gat of footprint verschuift;
- wel aanpassen: de TSW-lead style (bestellijst), de torenlengte, de lengte van de afstandhouders en het
  hoogtebudget.

## 4. Reservering voor koelribben onder de MOSFET's
Er is hier niets ontworpen of gekozen. Dit is alleen een **gereserveerde ruimte** (`FIN_ZONE`, `FIN_H`,
`lc200-rc2_cooling-reservation_VOORLOPIG.stl`):

- **Plaats:** onder Q101 en Q102, print-x 13,1–33,5 en y 49,1–62,9. Aan de rechterkant is de zone ingekort, zodat er
  4,0 mm overblijft tot het PWR_B-pad van toren B. De zone ligt onder beide FET-centra.
- **Hoogte:** 9,3 mm onder de vermogensprint. Er blijft 3,0 mm lucht tot de weerstandslichamen (`FIN_TO_RESISTOR`).
- **Opbouw (voorbeeld):** gap pad op de CA-33-maskervensters, daarop een pinvinkoellichaam.
  - Pinvinnen, omdat de lucht per kolom uit een andere richting komt (§5).
  - Het lichaam hoort aan CHASSIS (TS-SAFE-12) en valt onder de isolatiebewaking.
  - De gap pad is de barrière.
- **Afstand tot celmetaal:** ≥ 4,0 mm tot torenpads, draadpads en boutkoppen (ASSUME, dezelfde waarde als de
  barrière; de vereiste waarde cel ↔ CHASSIS is VERIFY). Dit staat in
  `test_fin_reservation_sits_under_the_fets_and_clear_of_the_towers`.
- **Open voor de routing van de vermogensprint (strikte xfail `test_fin_reservation_is_clear_of_test_pads`):**
  - TP101 ligt 1,6 mm van de zone en moet verhuizen;
  - de CA-33-vensters (RC1: `copper_rev_a.THERMAL_WINDOWS`) staan nog niet op de RC2-vermogensprint.

  Beide vallen onder de routing. De print zelf hoeft niet opnieuw ontworpen te worden.
- **Zonder extra koeling:** de module blijft werken zonder koelribben, via het PCB-koper (HW-002 besluit 15).
  - Of extra koeling nodig is, beslist de IR-meting bij 28 A (O-35).
  - De reservering kost niets aan de BOM.
  - Het testdummyblok `print_fin-envelope_VOORLOPIG.stl` (20,4 × 13,8 × 9,3) kun je onder de mock-up houden om de
    ruimte te passen.

## 5. Luchtkanaal onder de vermogensprinten en de klemconstructie
**Het kanaal.** Tussen de bovenkant van de weerstanden (15,0) en de vermogensprint (27,3) ligt een kanaal van 12,3 mm
hoog (`flow_areas`, `test_channel_flow_areas`).

| Richting | Vrije doorsnede per module | Wat het beperkt |
|---|---|---|
| **Dwars op het paar** | 639,6 mm² (12,3 × 52 mm tussen de moffen) | vrijwel niets: de rails (tot 8,5 mm) liggen onder de bovenkant van de weerstanden; alleen boutkoppen van A/B (3,3 mm) |
| **Langs het paar, door één klemeinde** | 144 mm² (4 mm tussen plafond en platform, naast de hals) + 42 mm² luchtramen = **186 mm²** | het platform (6 mm) en het plafond plus de eindwand (tot 17,3 mm) |

**Wat dat voor één centrale ventilator betekent.** De opstelling 3 / 2x2 / 3 heeft twee oriëntaties:
- de buitenkolommen (L1–L3, R1–R3) liggen met de lengte langs X;
- het middenblok (M1a–M2b) ligt met de lengte langs Y.

Een rechte luchtstroom gaat dus bij één groep dwars door de modules en bij de andere groep in de lengte.

- **Voorstel: luchtstroom langs Y** (de zijde van 170 mm).
  - De zes buitenmodules krijgen dan dwarsstroom: vrij, 640 mm² per module, en de kolommen liggen in lijn met
    tussenruimtes van 5 mm.
  - De vier middenmodules krijgen langsstroom door twee klemeinden: 186 mm². Dat is de flessenhals (< 30 % van dwars).
- **Alternatief:** een eigen luchtgeleiding of plenum per groep. Dat hoort bij het koelontwerp na O-35, niet nu.
- **Warme lucht:** de lucht in het kanaal strijkt over de weerstandslichamen en wordt daar voorverwarmd. Geforceerde
  koeling is effectiever dan vrije convectie, maar de FET's krijgen geen koude lucht. Meten (O-35), met de in- en
  uitgaande luchttemperatuur (§7).

**Klemconstructie geoptimaliseerd** (`platform_windows`, `test_platform_air_windows_keep_the_clamp_and_the_inserts`):
- Er zijn twee luchtramen van 5,25 × 4 mm door elk printplatform, in de lengte van het paar. Dat geeft +29 %
  doorstroom per klemeinde.
- Er blijft ≥ 2,0 mm wand rond de M3-inserts en rond de kom van toren L, en een huid van 2,0 mm onder de print. De hals
  blijft heel.
- Plafond, eindwand, zijwanden, flenzen en rails (de klemfunctie op de weerstanden) zijn **niet** veranderd.
  `test_ceiling_is_preloaded_onto_the_bodies` en de andere frametests blijven gelden.
- Verder openen kan niet zonder het platform te verzwakken. Het platform draagt de print en de inserts. Een grotere
  stap is een ander platformconcept, en dat hoort pas na de thermische meting.

## 6. Wat veranderd is en wat open blijft
**Veranderd:**
- `stack_study`: `board_gap` 10 (REQ sinds 15-12, §7), `ABOVE_CONTROLLER`, fitverklaring, ondergrenzen, TSW-venster;
- `config_modes.TOWER_L` is 10, plus het draadmodel;
- `bracket_rc2`: luchtramen;
- `stl_rc2`: hoogtes, TSW-pinnen, koelreservering en dummy;
- conceptmodel;
- STL-set (MANIFEST).

**Open, VERIFY:**
- TSW-lead style met C binnen 13,56–15,93;
- minimale BCS-insteek;
- beschikbaarheid van M6-torens van 10 mm en M3-afstandhouders van 10 mm;
- hoogte van PS401;
- M6-schroefdraadverbinding in de toren van 10 mm (draaglengte en aanhaalmoment, 4,0 mm per kant is ASSUME);
- isolatieafstand cel ↔ CHASSIS voor een koellichaam;
- *(opgelost 16-12)* TP101 en de andere testpads blijven ≥ 4,0 mm van de koelzone (`FIN_KEEPOUT`). De CA-33-vensters
  liggen op de RC2-vermogensprint, één per drainpocket (één net per opening) en binnen de koelzone
  (`test_ca33_mask_windows_under_the_fets_inside_the_fin_zone`);
- een nieuwe proefpassing met de mock-ups van 10 mm.

## 7. Besluit Vincent (15-12-2026)
- **GO voor 10 mm PCB-tussenruimte als nieuwe nominale ontwerpmaat.** `stack_study.board_gap` en
  `config_modes.TOWER_L` zijn nu REQ.
- **Bouwhoogte 52,5 mm is acceptabel.** Blijkt PS401 lager, dan is dat meegenomen winst. Geen componentwijziging
  alleen om de laatste 2,5 mm naar 50 mm te halen.
- **Behouden:** de koelribreservering (§4), de luchtramen in de klem (§5) en de mogelijkheid voor centrale geforceerde
  koeling (§5).
- **Nog verifiëren (VERIFY, vóór de mechanische vrijgave):**
  1. de werkelijke PS401-hoogte (datasheet of meting; `ABOVE_CONTROLLER["PS401"]`, nu 12 ASSUME);
  2. de Samtec-pinlengte: TSW-lead style met C binnen 13,56–15,93 mm, plus de minimale BCS-insteek (§3);
  3. de M6-schroefdraadverbinding in de toren van 10 mm: 4,75 mm draad per kant, minimaal 4,0 ASSUME (§3);
  4. de isolatieafstand cel ↔ CHASSIS voor koelribben of een koellichaam (4,0 mm ASSUME, §4).
- **Thermische kwalificatie** meet ook de **in- en uitgaande luchttemperatuur** (HW-010 §7).
- De vermogensprint mag verder worden gerouteerd. TP101 uit de koelzone en de CA-33-vensters horen daarbij
  (beide gedaan op 16-12, §6; stand van de routing in HW-013 §11).
- De gebruiker voert de nieuwe fysieke proefpassing uit met de beschikbare STL's (`~/Downloads/lc200-rc2-print/`).
- **Geen verdere mechanische optimalisatie** zonder concrete aanleiding uit die proefpassing. Geen bestelling, geen
  merge.
