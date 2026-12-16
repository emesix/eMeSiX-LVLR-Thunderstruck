# HW-010 — LC200 rev. A RC2: ontwerpbasis (13-12-2026)

Status: **ontwerpbasis, RC2 in voorbereiding.** Besluiten: ADR-0015 (aanvaard), HW-008 (DfR), HW-009 (studie).
Rekenwerk: `hardware/lc200/kicad/tools/stack_study.py`, tests `tests/test_stack_study.py`. Geen bestelling, geen merge.

## 1. Twee prints
| | Vermogensprint (4L) | Controllerprint (2L) |
|---|---|---|
| Inhoud | Q101/Q102, RS101, D101, J101–J106, gate driver, Kelvin-filter, INA181, VREF, trip-keten (TLV1704, latch, AND, UVLO, heartbeat-pomp), delers en buffers, NTC-pads, U401/3V3A, NT401 | PS401, primaire LDO, RS-485 (U302), isolator U301, daisy J301/J302, MCU U601, SWD J601, LED's |
| Domeinen | één celdomein + CHASSIS-montage, **geen SYS** | SYS en cel, met de barrière |
| Veilig zonder de andere print | ja: geen 12V_ISO → UVLO, pull-downs, AC-gekoppelde heartbeat | n.v.t. |

## 2. Verbinding tussen de prints
- **Keuze: gesloten, gecodeerde box header 2 × 13 op beide prints met een korte 26-polige flatcable.**
- **Kandidaat-header:** C19193812, XDFH-0254-2*13P (JLCPCB 13-12: 3818 op voorraad, extended, ~$0,44).
  Afmetingen en codering: **VERIFY** in de datasheet vóór de footprint.
- **Waarom deze keuze:**
  - De JLCPCB-catalogus heeft geen 2 × 13-pinheaders met lange pinnen. Socket 8,5 mm plus header 11,5 mm geeft alleen
    de oude ~11 mm.
  - Lange stackingheaders zouden een tweede leverancier en handsolderen vragen, en zijn **niet gecodeerd**.
  - De box header is gecodeerd. Dat is de poka-yoke tegen een verkeerd geplaatste controller.
  - De hoogte wordt bepaald door de afstandhouders en niet door de connector. Een andere hoogte na de proefpas kost
    alleen een andere kabel.
- **Geen verwisseling met de daisy:** daisy is 2 × 5, de stackverbinding 2 × 13.
- **Afstandhouders:** kunststof, M3. Er loopt geen galvanisch pad via de montage.
- **Pinindeling** (HW-009 §4):
  - 19 netten, met massapinnen tussen de ADC-signalen;
  - 12V_ISO aan één uiteinde, tussen massapinnen;
  - reservepinnen voor vrije I/O.
- **Serieweerstanden van R3 op de vermogensprint.**
- **Kabel verkeerd geassembleerd** (Vincent 13-12): de codering voorkomt alleen omgekeerd insteken. Er blijven drie
  maatregelen:
  - de pinindeling zo kiezen dat de **spiegelpositie** van 12V_ISO (pin n ↔ 27 − n bij een gedraaide stekker) een
    reserve- of NC-pin is, en geen massa- of logicapin;
  - kabels kant-en-klaar kopen of met één mal persen;
  - een doorgangstest van elke kabel bij de ingangscontrole.

## 2a. Systeemkabel: SATA-voedingssplitter als buskabel (Vincent 13-12)
**Besluit:**
- SYNC vervalt, net als RSV1/RSV2. Synchronisatie gaat via RS-485 (ADR-0003 optie A + C), zonder eigen ader.
- Er blijven **5 aders** over: AUX24, SYS_GND, RS485_A, RS485_B en HEARTBEAT.
- Dat zijn precies de 5 aders van een **SATA-voedingssplitter**: 18 AWG, 1-in-5 of 1-in-6, kant-en-klaar, gecodeerd.
  Twee armen van 1-in-5 vanuit de main bedienen 10 modules.
- Per controller komt er **één** SATA-voedingsconnector (apparaatzijde, male). J301/J302 (2 × 5 IDC) vervallen.

**Pin-indeling (SATA power: elke ader bedient een groep van drie pinnen; volgorde in de kabel = groepsvolgorde):**

| SATA-pinnen | PC-functie | LC200 | Waarom |
|---|---|---|---|
| 1–3 | 3,3 V | RS485_A | A en B naast elkaar, aan één kant van de kabel |
| 4–6 | GND (pin 4 lang) | RS485_B | |
| 7–9 | 5 V | AUX24 | DC-ader tussen de bus en de massa |
| 10–12 | GND (pin 12 lang) | SYS_GND | massa maakt als eerste contact |
| 13–15 | 12 V | HEARTBEAT | **buitenste ader, alleen naast SYS_GND**: geen overspraak van A/B |

**Waarom HEARTBEAT niet tussen A en B ligt** (review ChatGPT 13-12; een eerdere versie van deze tabel had dat wel):
- Elke module heeft op HEARTBEAT alleen R306 = 100 kΩ naar SYS_GND. Bij 5 modules per arm is dat 20 kΩ.
- **Bij een gebroken heartbeatader zweeft het stuk erachter** op die 20 kΩ. RS-485-verkeer op een ader ernaast kan dan
  via de kabelcapaciteit pulsen inkoppelen. Die pulsen kunnen de ladingspomp een heartbeat laten zien.
- Dat is één enkele fout die de watchdog uitschakelt.
- **Maatregelen in RC2:**
  - HEARTBEAT als buitenste ader, alleen naast SYS_GND;
  - R306 omlaag naar 10 kΩ (bron belast: 10 × 10 kΩ = 1 kΩ, 3,3 mA bij 3,3 V);
  - DNP-footprint voor een C over R306 (RC-filter), te vullen na de meting.
- **Kwalificatieproef (§7):**
  - heartbeatbron los, met maximaal RS-485-verkeer: HB_OK moet afvallen;
  - HEARTBEAT apart kortgesloten naar A en naar B, zonder vermogensbelasting: HB_OK moet afvallen.

**Verkeerd aansluiten:**
- **Een pc-voeding op een LC200:** gedrag **niet gespecificeerd**. AUX krijgt 5 V, buiten het bereik van PS401
  (21,6–26,4 V). De datasheet zegt niets over gedrag daaronder. HEARTBEAT krijgt 12 V statisch: de gate blijft uit,
  maar U301 kan via R305 beschadigd raken.
  - Een eerdere versie zei "12 V op AUX: geen schade". Dat volgde niet uit de datasheet, en de primaire LDO zou er
    gewoon op werken. Die bewering is ingetrokken.
- **Een Thunderstruck-kabel in een pc-schijf:** 24 V op de 5 V-ingang. Dat is schade.
- **Maatregel:** kabels en connectoren labelen ("24 V – niet voor pc"), en geen pc-voeding in de behuizing. Een
  mechanische blokkering zou de standaardconnector onbruikbaar maken; dat weegt niet op tegen een label.

**Te controleren vóór gebruik (doorgangstest, 5 minuten):**
- **5 aparte aders:** goedkope splitters missen soms de 3,3 V-ader.
- **De twee oorspronkelijke massagroepen (4–6 en 10–12) zijn nergens onderling verbonden**, niet in de kabel en niet
  in een stekker.
- **Printconnector:** JLCPCB heeft op 13-12 geen losse 15-polige SATA-voedingsconnector op voorraad. Hij wordt dus
  apart gekocht en met de hand gesoldeerd. Footprint uit de tekening van het gekochte onderdeel (VERIFY).
- **Stroom:** twee armen van 1-in-5 met de main in het midden, ~0,55 A worst case per arm, op 18 AWG. De pinrating van
  de connector: VERIFY.
- **RS-485:** terminatie alleen aan de twee verre uiteinden (JP301), niet op de main.

## 3. Hoogtebudget (70 mm binnenhoogte)
| Laag | mm | Tag |
|---|---|---|
| Profiel weerstandspaar | 15,0 | MEASURED |
| Vrije ruimte onder de vermogensprint (bracket v5, §11) | 12,3 | PROPOSED |
| Vermogensprint | 1,6 | REQ |
| Tussen de prints (standaard M6-toren, HW-013; was 21) | 20,0 | REQ |
| Controllerprint | 1,6 | REQ |
| SATA-systeemconnector met stekker (§2a) | 10,0 | ASSUME |
| **Totaal / marge tot het deksel** | **60,5 / 9,5** | *vervangen (15-12): de proefpassing gaf 62,93 mm; PS401 (12) was niet meegeteld. Nieuw budget met 10 mm tussenruimte: 52,5 / 17,5, HW-014 §2* |

**Gevolgen:**
- *(15-12, HW-014 §2: de controller ligt wél boven de FET's, beide printen zijn 50 × 82,5 mm. De koelreservering ligt nu onder de vermogensprint.)* Boven Q101/Q102 blijft ~39 mm vrij (met bracket v5, §11), mits de controller niet boven de FET's ligt. Dat is ruim genoeg voor een eventueel
  koellichaam aan CHASSIS en voor luchtstroming.
- (Vervallen door §2a: de daisy wordt een SATA-connector.) Een flatcable die recht omhoog uit de daisy komt, paste niet goed in de marge. **Haakse daisy-headers** waren de
  KISS-oplossing (componentkeuze in RC2).
- De ventilator komt naast de stack, niet erboven.
- **De 60,5 mm is een rekenwaarde.** Hij moet inclusief kabelbochten en connectoren fysiek worden bevestigd. Dat gebeurt
  met de STL-stack en de proefpas.

## 4. Koeling (geen nieuwe constructies)
- TOLL's blijven.
- Rond Q101/Q102: maximaal koper op alle lagen en thermische via's in de drainpads, buiten de Kelvin-taps.
- De CA-33-maskervensters onder de FET's blijven, voor een eventuele isolerende gap pad.
- **Geen** koellichaam ontwerpen. Kwalificatie volgens §7.

## 5. Geïsoleerde SWD
- U601 staat op het celdomein (ISO_DGND). J601 (3V3_ISO, SWDIO, SWCLK, NRST, ISO_DGND) blijft daar, **zonder enige
  SYS-verbinding** (wordt getest).
- **Debuggen alleen via een USB-isolator tussen pc en probe**, of met een laptop op batterij zonder andere aansluitingen.
  De isolatiespanning van die isolator moet hoger zijn dan de hoogste spanning van de bank naar PE: **VERIFY** bij de
  keuze. Zonder isolator wordt de cel via de pc met PE verbonden (TS-SAFE-12).
- Optioneel, voor later: firmware-update via RS-485 met de systeembootloader van de STM32C031. Pinnen en bootvoorwaarden
  moeten eerst worden gecontroleerd (**VERIFY**, AN2606). Geen hardwarewijziging nodig als PA9/PA10 de USART zijn.

## 6. Correcties in RC2
**Bestelstoppers uit RA-001:**

| Punt | Correctie |
|---|---|
| R1 | Keep-out rond de M3-gaten op alle lagen, gaten buiten celkoper. Op de vermogensprint geen SYS meer |
| R2 | J103/J105-positie na de proefpas; contour volgens voorstel B (~117 mm) |
| R3 | Serieweerstanden 10 kΩ op de vermogensprint, voor elk net dat binnenkomt |
| R4 | Primaire LDO herberekend op het werkelijke maximum, met serieweerstanden in 1206 |
| R6 | RS-485-failsafe: bias herberekenen op ≥ 200 mV met terminatie aan beide uiteinden |
| R8 | RE̅ los van DE, of een pull-up op RO |
| R21 | Afhankelijk van de AUX-bron (open vraag) |

**Goedkope preventieve correcties:**
- R7: RC op /CLR;
- R9: retour van de gate driver over ISO_DRV_GND/ISO_DGND, niet via ISO_AGND;
- R10: geen blank koper aan de onderzijde tegenover de klembehuizing, behalve de CA-33-vensters;
- R17: bekende latchtoestand bij opstarten;
- R19: ADC-pinnen gecontroleerd tegen de datasheet;
- O-39: DNP-snubber over D101.

**DfR volgens HW-008:** testpads, 0 Ω-scheidingspunten (alleen waar open veilig is), DNP-opties en een padrij voor
reserve-I/O.

## 7. Thermische kwalificatie (op de 2 kwalificatie-exemplaren)
- 28,0 A DC maximaal per LC200 (CA-44): continu apart kwalificeren met IR of thermokoppel op Q101/Q102, RS101 en de
  MCU-zone (O-35).
- **Lucht:** meet bij elke thermische meting ook de in- en uitgaande luchttemperatuur (thermokoppel in de luchtstroom vóór
  en na de module, besluit Vincent 15-12, HW-014 §7). Zo is de temperatuurstijging van de componenten terug te rekenen
  naar de lucht die ze werkelijk krijgen, met en zonder centrale ventilator.
- 39,6 A piek: alleen voor toekomstige AC-configuraties, als puls.
- De primaire toepassing blijft kortstondige startmotorbelasting.
- **Heartbeat-foutproef** (§2a): bron los met maximaal RS-485-verkeer, en HEARTBEAT kortgesloten naar A en naar B.
  HB_OK moet in alle gevallen afvallen.
- Pas na de meting: eventuele gap pad (CA-33), en daarna een koellichaam aan CHASSIS.

## 8. Kosten: 15 vermogensprints + 15 controllerprints
- **$363–481** in totaal, ~$24–32 per set (`test_rc2_cost_for_15_plus_15_boards`).
- Onderdelen uit de JLCPCB-snapshot van 13-12.
- Fabricage, setup, verzending, THT-solderen van de box headers en de flatcable zijn ESTIMATE.
- Wordt herrekend uit de definitieve RC2-BOM.

## 10. AUX-voeding (R21, besluit Vincent 13-12)
- **AUX = een aparte, gestabiliseerde 24 V DC-voeding, 5 A / 120 W, voor het hele systeem:**
  - de LC200-controllers;
  - de toekomstige MSP;
  - de ventilatoren;
  - de centrale besturing.
- De Arrinew-acculader (12 V/12 A, 24 V/8,5 A, automatische laadregeling, pulsmodus) is een **goedkope consumentenlader (~€30) en een testobject: geen AUX, geen referentie**.
  Het is geen gestabiliseerde voeding, en zonder accu is niet gegarandeerd dat hij spanning levert.
- **PS401 blijft.** Het ingangsbereik (21,6–26,4 V, piek 30 V/1 s) dekt een gestabiliseerde 24 V-voeding.
  - Een module met 9–36 V ingang is niet nodig: geen herontwikkeling van de voedingsarchitectuur.
  - Een 12 V-AUX blijft mogelijk als alternatieve BOM (B12xx, dezelfde SIP-4-pinout).
- **Instelling:** de uitgangspotmeter staat op **24,0 V ± 0,5 V**, gemeten. Bij +10 % zit hij precies op de 26,4 V-grens
  van PS401.

| Belasting | W (worst case) | Bron |
|---|---|---|
| LC200, per stuk | 2,58 | PS401 1 W bij 75 % + primaire kant op de resistieve grens (24 − 3,3)/400 Ω = 52 mA |
| 10 × LC200 | 25,8 | `test_system_aux_budget…` |
| MSP gate en logica | 10 | ASSUME, reservering |
| Centrale besturing | 15 | ASSUME, reservering |
| Ventilatoren | 10 | ASSUME, reservering |
| **Totaal** | **60,8** | 120 W geeft **~2× marge** |

**Daisy-keten met 10 modules**, met de voeding op −2 % en de primaire stroom op zijn grens:
- de laatste module krijgt 23,3 V, ruim boven 21,6 V;
- de eerste hop voert 1,09 A, onder de pinlimiet na derating.

De reserveringen voor MSP, besturing en ventilatoren worden vervangen zodra er ontwerpen zijn. Bij RC2 wordt de
LC200-waarde herrekend met de nieuwe LDO-voeding (R4).

## 11. Montagebracket (Vincent 13-12)
- **Generator:** `bracket_rc2.py`. Bestanden in `hardware/lc200/mech/lc200-rc2-bracket/`: README, STL, tests in
  `tests/test_bracket_rc2.py`.
- **Onderdelen:** één geprint frame (ASA) met M3-smeltinserts, een boormal en een insert-proefblokje.
- **Frame v5 (Vincent 13-12): één stuk, meegeschroefd met de weerstanden.**
  - Twee L-rails buiten de lippen verbinden beide klemdelen. De rail buigt 5 mm naar binnen als **flens op de lip**,
    met een gat Ø 3,4 boven elk lipgat (`test_flanges_are_screwed_down_with_the_resistors`).
  - De vier lipschroeven klemmen flens + lip op het koellichaam. Frame, weerstanden en koellichaam worden één unit.
  - Het plafond van de klemdelen ligt 0,2 mm te laag. Bij het aandraaien drukt het beide weerstanden omlaag bij de
    naad, zodat de binnenkanten niet omhoog kunnen (`test_ceiling_is_preloaded_onto_the_bodies`). De zijwanden drukken
    met 0,15 mm klem op de lipranden.
  - Per uiteinde een **vierkante hals** van 6 × 6 × 4 mm, midden onder het printplatform: een ~10× kleinere warmteweg
    dan een volle plaat (`test_neck_decouples_the_pcb_platform`). Met soepele aansluitdraden is de print daarmee
    zo goed als ontkoppeld.
- **Risico, bewust geaccepteerd (Vincent 13-12):** de flens zit nu in het klempad. Kunststof onder een schroefkop
  kruipt als het warm wordt, en dan neemt de klemkracht af.
  - Materiaal: ASA of ABS. PETG en PLA worden bij de lip te zacht.
  - Bij de kwalificatie: de lipschroeven na de eerste warme run natrekken, en de klemkracht na een paar cycli
    controleren (§7). De bodemtemperatuur van de weerstand bepaalt hoe hard dit is: meten.
- **Montage:** alle schroeven van bovenaf.
  - De vermogensprint krijgt **vier toeganggaten** boven de lipschroeven, met een CHASSIS-keep-out (R1).
  - De controller zit op nylon afstandhouders, male-female, die tegelijk de vermogensprint op de inserts klemmen.
- **Aansluitdraden (Vincent 13-12, gemeten):**
  - rond Ø 2 mm, ~12,5 mm lang;
  - de laatste 5,5 mm plat, 0,85 × 3,75, met het platte vlak **verticaal** en een gat Ø 1,8 op 9,75 mm van het
    lichaam;
  - elke draad voert de helft van de celstroom (twee weerstanden parallel).
- **Aansluiting:** J103–J106 liggen 2,5 mm binnen de draadgaten van de weerstanden (gebruiker 13-12: de draden
  worden iets naar binnen gebogen). Een kort stukje 2,5 mm² wordt plat tegen het lipje gesoldeerd en loopt met een
  kleine knik omhoog naar de pad.
- **Contour van beide prints: 50 × 82,5 mm**, gecentreerd boven het weerstandspaar van 42 mm (4 mm overstek per
  kant). RC1 was 50 × 107. De eerdere aanname van 12,5 mm voor de draadlengte is nu gemeten.
  - Breedte: eerst 42 mm; verbreed op besluit van de gebruiker (13-12) omdat 42 mm op 4 lagen niet te routeren was.
    4 mm extra per kant is volgens de gebruiker geen probleem.
  - **Lengte: 82,5 mm (REQ gebruiker 13-12: 80–82,5; eerst 87,5).** De lengte is de harde grens, want de paren liggen
    op het koellichaam met de draadeinden naar elkaar toe (foto's [1](img/hw010-koellichaam-10-paren-1.jpg),
    [2](img/hw010-koellichaam-10-paren-2.jpg)). De pads liggen 1 mm van de printrand, dus 7,25 mm van het
    weerstandslichaam: 2,5 mm binnen het draadgat (`test_power_board_length_follows_the_measured_leads`).
  - **82,5 is de ondergrens met dit frame:** het gat van J103–J106 (Ø 2,5) raakt dan precies de buitenkant van de
    eindwand van de beugel (0 mm speling). Bij 80 mm zou de draad door de eindwand moeten. Korter kan alleen met een
    dunnere of uitgesparde eindwand.
  - **Indeling op het koellichaam (`heatsink_fit`, maat ~300 × 170 is VERIFY, HW-001 §2):** volgens de opstelling uit
    HW-002 §1 (3 dwars, 2 × 2 langs, 3 dwars) liggen in het midden twee printen kop aan kop over de breedte van
    170 mm. Met 82,5 mm blijft daar **5 mm** over; met 87,5 mm was het −5 mm (paste niet). Buitenkolommen: 20 mm over
    de breedte; over de lengte 35 mm. Het bruikbare vlakke deel en de exacte maat van het koellichaam zijn nog niet
    gemeten, dus dit is een schatting. **Advies: meet het vlak (lengte × breedte binnen de groef).**
- **Hoogte:** de onderkant van de vermogensprint ligt op 27,3 mm (12,3 mm boven de ribben).
  - Het hoogtebudget (§3) is daarmee 60,5 mm, met 9,5 mm marge, gerekend met een haakse SATA-connector plus stekker van
    ≤ 10 mm (ASSUME, VERIFY op het gekozen onderdeel).
  - Boven de FET's blijft 38,8 mm vrij. *(Vervallen 15-12: 7,7 mm tot de controller, HW-014 §2.)*

## 9. Volgorde en status
1. Generator splitsen in twee KiCad-projecten (power/controller), met de correcties uit §6 en de DfR-onderdelen.
   Nieuwe onderdelen eerst tegen de datasheet en de LCSC-voorraad.
   - **1a (gedaan, 13-12):** zuivere splitsing van de RC1-netlijst in `hardware/lc200/kicad-rc2/`
     (`lc200_rc2.py`, `generate.py --rc2`): vermogensprint 110 onderdelen, controller 44, ERC 0/0 op beide.
     De 19 netten over J701/J702 zijn gelijk aan HW-009 §4. Pinout bestand tegen een gedraaide stekker
     (`tests/test_rc2_split.py`).
   - **1b controller (gedaan, 13-12):** `controller_rc2()` in `lc200_rc2.py`, datasheets gecontroleerd
     (`tests/test_rc2_controller.py`):
     - J301/J302 vervallen; **J303** SATA-voedingsconnector volgens §2a (footprint placeholder, VERIFY op het gekochte
       onderdeel);
     - R4: R403–R406 in 2512 (1 W), samen nog steeds 400 Ω;
     - R6: bias 390 Ω, 236 mV in rust;
     - R8: R307 10 kΩ pull-up op RX_SYS;
     - R306 = 10 kΩ, met C304 (DNP) eroverheen;
     - R19: ADC-pinnen bevestigd (DS13867 Rev 3).
   - **1b vermogensprint en DfR beide prints (gedaan, 13-12):** `power_rc2()` en `_controller_dfr()`: R3 (R520–R526),
     R7 (R527/C527), R9 (NT401 naar het sterpunt), R17 (DNP), O-39 (DNP-snubber), alle HW-008-voorzieningen.
     Matrix en werkbankprocedures: **HW-011**. Vermogensprint 147 onderdelen, controller 63; ERC 0/0.
2. ERC/DRC/parity per print, tests per RA-001-punt (de xfails voor R1/R2 worden groen).
3. Layout:
   - **Controller (eerste layout, 13-12):** `layout_rc2_ctrl.py` → `kicad-rc2/controller/lc200_ctrl.kicad_pcb`, 2 lagen,
     gerouteerd met freerouting, DRC + schematic parity 0/0/0 (`tests/test_pcb_rc2_ctrl.py`).
     - **Zelfde omtrek als de vermogensprint, 50 × 82,5 mm** (Vincent 13-12: "alles dezelfde maat"; maat sinds 13-12), doorgestapeld op
       dezelfde vier nylon M3-staanders boven de frame-inserts (x 4/38 mm in paarcoördinaten = 8/42 op de print, `bracket_rc2.INSERT_X`).
     - SYS bovenaan: J303 SATA aan de korte kant, RS-485, LDO-keten (4 × 2512), PS401-ingang. Barrière van 4 mm op
       y = 38,5 mm (was 37, toen 41 voor de DfR-onderdelen; −2,5 mee met de kortere print); alleen U301 en PS401 overbruggen hem.
     - Cel eronder: MCU, SWD (linkerrand), LED's (linkerrand). **J702 op de onderkant** (Vincent 13-12), stekker omlaag
       de spleet in, x 24,7–34,7 mm. J701 op de vermogensprint komt zijdelings verschoven, zodat de stekkers niet botsen.
     - Open: J303-footprint (placeholder, VERIFY op het gekochte onderdeel); positie J701 bij de layout van de
       vermogensprint.
   - **Vermogensprint (in uitvoering, 13-12, nog niet gerouteerd):** `layout_rc2_power.py`, 4 lagen, 50 × 82,5 mm
     (`tests/test_pcb_rc2_power.py` slaat over zolang er geen print is). Plaatsing past; routing nog niet (zie onder).
     Keuzes zijn PROPOSED en ter review:
     - J103/J105 (PWR_A) en J104/J106 (RES_LO) 2,5 mm binnen de draadgaten (x 17,5/32,5 op de print; y 4,0/78,5).
     - Vier staandergaten (x 8/42 op de print) plus vier **toeganggaten Ø 4,3** boven de lipschroeven (CHASSIS). Rond alle acht
       gaten een koperloze ring van Ø 8 mm op alle lagen (RA-001 R1).
     - Onder de print liggen de frameplatforms (y 7,75–17,75 en 69,75–79,75). Daar staan geen moeren, pinstaarten of
       onderdelen op de onderkant. J101/J102 (M6) zitten daarom boven het weerstandslichaam (y 27 en 42,5); de moer
       komt in de spleet van 12,3 mm.
     - Vermogenstrap aan het RES_LO-einde. Een RES_LO-strook en een pocket voor de drain van Q101 aan de linkerkant,
       een PWR_B-pocket met de drain van Q102 aan de rechterkant. D101 overbrugt beide pockets. De sources gaan omhoog
       naar ISO_GND en SRC_B, met RS101 ertussen. PWR_A loopt over L3/L4 naar J101 en PWR_B over L3/L4 naar J102.
       Stitching-via's (0,8/0,4) verbinden de pockets met alle lagen. L2 is het ISO_AGND-vlak.
     - J701 (box header 2 × 13) staat verticaal links. De pinstaarten blijven vrij van het platform.
     - **De 26 testpads zitten op de onderkant**, in het lichaamsgebied: de werkbankzijde (HW-011 §2). Op de bovenkant
       is geen ruimte meer: de 121 andere footprints passen alleen als de testpads onderop staan.
     - **Breedte:** op 42 mm bleven na twee runs freerouting 14 verbindingen open, waaronder de Kelvin-lijnen. Het
       ISO_AGND-vlak op L2 raakte versnipperd. **Besluit gebruiker 13-12: bredere print, 50 mm** (de RC1-breedte),
       gecentreerd boven het paar. De gaten blijven op dezelfde plek ten opzichte van het paar. Lengte daarna 87,5 → 82,5 mm
       (gebruiker 13-12, zie §11). De plaatsing schuift mee met het weerstandslichaam (`DY` = −2,5 mm); de draadpads
       blijven 4 mm van de rand.
     - **Routing op 50 mm (13-12): nog niet rond.** Freerouting laat 25 verbindingen open. Het gaat vooral om netten die via
       vlakken moeten aansluiten (ISO_GND, ISO_AGND), om 3V3_ISO en om het Kelvin-paar. Volgende stap: vlaknetten uit de
       autorouter halen (aansluiten via fanout en vlakken), Kelvin en de netties met de hand zoals RC1, daarna de
       signalen routen.
     - Open: stroombelasting PWR_A/PWR_B op de binnenlagen (koperdikte binnenlagen kiezen bij de bestelling, nog niet
       gerekend), de Kelvin-route (door freerouting, niet met de hand) en de thermiek van de FET-pockets.
4. STL: beide prints en de complete stack in de behuizing van 70 mm.
5. Fab-pakketten per print, kostenherberekening, review in PR.

**Open:**
- de proefpas (J103/J105);
- de onafhankelijke audit (bevindingen meenemen zodra beschikbaar);
- de productievrijgave.
