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

## 2a. Systeemkabel: één buskabel in plaats van een daisy-chain (Vincent 13-12)
- **Eén lange 10-aderige flatcable met een IDC-stekker per module**, net als een oude IDE-kabel. Per controller komt
  er dan **één** 2 × 5-header (J301). J302 vervalt.
- **Wat dat oplevert:**
  - ~214 mm² en een connector minder op de krappe controller;
  - een slecht contact bij één module treft alleen die module. Bij een daisy-chain valt alles erachter uit;
  - AUX loopt door een ononderbroken ader in plaats van via twee contacten en printbanen per module.
    De daisy-berekening (§10) is daardoor de pessimistische grens.
- **RS-485:**
  - de aftakking is alleen de printbaan naar U302, dus de stub blijft kort;
  - terminatie alleen aan de twee **uiteinden** van de kabel (JP301 op de laatste module, of op de MSP/main);
  - twee armen vanuit de main mogen, mits de main dan **midden** in één bus zit, zonder eigen terminatie.
    Anders worden het twee afzonderlijke RS-485-poorten.
- **Pinout ongewijzigd** (ADR-0007): 1–2 AUX24, 3–4 SYS_GND, 5 A, 6 B, 7 HEARTBEAT, 8 SYNC, 9–10 reserve.
  - Een verkeerd geperste stekker legt pin n op 11 − n. AUX komt dan op de lege pinnen 9–10 en de module blijft
    spanningsloos.
  - In het slechtste geval verstoort hij de heartbeat-ader, en dan gaan alle modules uit: de veilige kant.
  - De doorgangstest van elke kabel blijft verplicht.
- De aderdoorsnede van de flatcable (meestal 28 AWG) en de stroom per ader: **VERIFY** bij de kabelkeuze.
  De eerste meter voert worst case ~1,1 A over twee aders. Met twee armen is dat per arm de helft.

## 3. Hoogtebudget (70 mm binnenhoogte)
| Laag | mm | Tag |
|---|---|---|
| Profiel weerstandspaar | 15,0 | MEASURED |
| Vrije ruimte onder de vermogensprint | 2,0 | ASSUME |
| Vermogensprint | 1,6 | REQ |
| Tussen de prints (~11 + 10 extra) | 21,0 | REQ |
| Controllerprint | 1,6 | REQ |
| Daisy-header met stekker | 19,2 | ASSUME |
| **Totaal / marge tot het deksel** | **60,4 / 9,6** | `test_rc2_stack_fits_the_70_mm_housing` |

**Gevolgen:**
- Boven Q101/Q102 blijft ~49 mm vrij, mits de controller niet boven de FET's ligt. Dat is ruim genoeg voor een eventueel
  koellichaam aan CHASSIS en voor luchtstroming.
- Een flatcable die recht omhoog uit de daisy komt, past niet goed in 9,6 mm marge. **Haakse daisy-headers** zijn de
  KISS-oplossing (componentkeuze in RC2).
- De ventilator komt naast de stack, niet erboven.
- **De 60,4 mm is een rekenwaarde.** Hij moet inclusief kabelbochten en connectoren fysiek worden bevestigd. Dat gebeurt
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
- 39,6 A piek: alleen voor toekomstige AC-configuraties, als puls.
- De primaire toepassing blijft kortstondige startmotorbelasting.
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

## 9. Volgorde en status
1. Generator splitsen in twee KiCad-projecten (power/controller), met de correcties uit §6 en de DfR-onderdelen.
   Nieuwe onderdelen eerst tegen de datasheet en de LCSC-voorraad.
   - **1a (gedaan, 13-12):** zuivere splitsing van de RC1-netlijst in `hardware/lc200/kicad-rc2/`
     (`lc200_rc2.py`, `generate.py --rc2`): vermogensprint 110 onderdelen, controller 44, ERC 0/0 op beide.
     De 19 netten over J701/J702 zijn gelijk aan HW-009 §4. Pinout bestand tegen een gedraaide stekker
     (`tests/test_rc2_split.py`).
   - **1b:** de correcties uit §6 en de DfR-onderdelen, elk als eigen stap.
2. ERC/DRC/parity per print, tests per RA-001-punt (de xfails voor R1/R2 worden groen).
3. Layout: vermogensprint (contour B, R1-keep-outs), controller ~50 × 45 mm naast de FET-zone.
4. STL: beide prints en de complete stack in de behuizing van 70 mm.
5. Fab-pakketten per print, kostenherberekening, review in PR.

**Open:**
- de proefpas (J103/J105);
- de onafhankelijke audit (bevindingen meenemen zodra beschikbaar);
- de productievrijgave.
