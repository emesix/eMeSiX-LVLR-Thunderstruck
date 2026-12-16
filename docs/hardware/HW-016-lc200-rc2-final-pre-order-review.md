# HW-016 — LC200 RC2: Final Pre-Order Review (16-12-2026)

Status: **blokkades gesloten (§10). Advies: GO voor fabricage** (§9), met de DFM-beoordeling van de Gerbers door
JLCPCB bij de offerte als laatste stap vóór de bestelling. De eerste review gaf NO-GO (§1–§8, ongewijzigd als
historie). Opdracht van Vincent (16-12): orderstops A-1 t/m A-7
uit HW-015 sluiten, maakbaarheid bij 2 oz / 1 oz, onafhankelijke controle van footprints, pinouts, oriëntaties en
mechanische interfaces, een laatste Design for Rework-beoordeling, bestelkosten voor 15 + 15 printen, het
fabricagepakket en de regressie. Architectuur en functionaliteit zijn bevroren. Er is niets ontworpen of
geoptimaliseerd, en er is niets besteld of gemerged. Dit document claimt geen compliance en geen productierijpheid.

Vrijgavestrategie (ongewijzigd): 15 sets fabriceren, 2 sets kwalificeren, daarna 13 sets vrijgeven.

Gecontroleerd: kandidaat `b245fe2` uit HW-015 (printen ongewijzigd), plus de correcties van deze review (§8).

**Werkwijze.** De controle van footprints, pinouts en mechanische onderdelen is gedaan door drie aparte agents, elk
zonder mijn conclusies:
- pinout per IC tegen de datasheet;
- JLCPCB-regels en -prijzen;
- mechanische tekeningen.

Ze lazen de printen met pcbnew en de datasheets van de fabrikant of LCSC. Ik heb hun blokkerende bevindingen zelf
nagekeken op de tekening (§2, A-1). De Samtec-prints zijn als vertrouwelijk gemerkt en staan niet in de repo. Ik
citeer alleen de maten.

## 1. Oordeel in één tabel
| Onderwerp | Uitslag | § |
|---|---|---|
| Pinout en behuizing van alle IC's, FET's, dioden en LED's (A-7) | **in orde**, geen afwijking gevonden | 4 |
| Uitlijning tussen de printen (J701 ↔ J702, gaten) | **in orde**: 26/26 pinnen op dezelfde plek met hetzelfde net, 4/4 staandergaten | 4 |
| Samtec BCS-socket J702A/B (A-1) | **blokkade F-1**: footprint mist de soldeerstaarten, J702A valt dan buiten de print | 2 |
| SATA J303 (A-2) | **blokkade F-2**: alle leverbare connectoren zijn through-hole, de footprint is SMD | 2 |
| Koper 2 oz buiten (A-3) | **blokkade F-3**: 0,15 mm sporen en afstand op de buitenlagen, onder de JLCPCB-regel voor 2 oz | 3 |
| J601, PS401, U403 (A-5), PS401-hoogte (A-6), banaanbus op de print (A-4) | **in orde** op tekening; A-4 blijft een inkoop- en kwalificatiepunt | 2 |
| Fabricagepakket | jobbestand had 1 oz op alle lagen: **gecorrigeerd** (2 oz / 1 oz) | 8 |
| Regressie | groen: ERC, DRC, pariteit en tests | 8 |

## 2. Orderstops A-1 t/m A-7
| # | Was | Uitslag | Status |
|---|---|---|---|
| A-1 | Samtec-footprints, insteekdiepte, staartlengte, pin 1 | Zie hieronder. **De footprint van J702A/B is fout.** | **open → F-1** |
| A-2 | SATA J303 placeholder | Geen SMD-variant leverbaar; footprint moet THT worden | **open → F-2** |
| A-3 | koperopbouw 2 oz / 1 oz | JLCPCB biedt 4 lagen met 2 oz buiten en 1 oz binnen. 1 oz binnen "hangt af van lagen en dikte": bevestigen in de offerte. Elektrisch nodig (HW-015 §3). De print voldoet niet aan de 2 oz-ontwerpregels (§3) | **open → F-3** |
| A-4 | banaanbus en brug | De print blokkeert niet. De controllergaten van Ø 13,0 laten alle drie de kandidaten door. De M6-pad op de vermogensprint (boring 6,4, pad 11,0) klopt. Open: geen enkele ≥ 30 A-bus met datasheet heeft M6 × 1. Dus een toren met M6 × 0,75 of M5 bovenin, of een adapter | **gesloten als PCB-orderstop**; inkoop I-3, kwalificatie C-7 |
| A-5 | J601, PS401, U403 tegen de tekening | Alle drie kloppen (tabel hieronder). Vastgelegd in HW-011 §5 | **gesloten** (op tekening) |
| A-6 | PS401-hoogte 12 mm (ASSUME) | Datasheet: 10,0 mm lichaam + 0,5 mm onder het lichaam ≈ **10,5 mm**, dus 1,5 mm winst. `stack_study` houdt 12 mm aan als conservatieve waarde | **gesloten**; één exemplaar meten blijft C |
| A-7 | pin 1 en pinfunctie per IC | Onafhankelijk gecontroleerd tegen de datasheets, geen afwijking (§4) | **gesloten** |

**A-1, Samtec in detail** (bronnen: BCS-print rev CK, TSW-print rev DN, HTSW-footprint):

| Maat | Ontwerp | Tekening | Gevolg |
|---|---|---|---|
| BCS-`-D-PE`/`-PE-BE`-staarten | J702 = één 2,54 × 2,54-veld, boring 1,0, alleen voor de doorgaande pinnen | Staarten **naar buiten gebogen**, rijafstand **0,30" (7,6 mm)**, lengte 3,25 ± 0,25 (fig. 4; `-PE-BE` "same as -D-PE") | **Socket is niet te solderen.** Staartrijen op ±3,8 mm van de hartlijn vallen bij J702A op x ≈ −0,1 (buiten de print). De binnenste rij van J702A komt op ~1,4 mm van J702B |
| BCS-lichaam | 7,37 | 7,44 REF voor `-PE` | 0,07 mm meer marge |
| BCS minimale insteek | 4,0 (ASSUME) | niet gevonden op de tekening | blijft VERIFY |
| Aanbevolen gat en pad voor de BCS-staarten | — | footprinttekening niet bereikbaar (Samtec 403) | **nodig voor F-1** |
| TSW-gat | boring 1,00, pad 1,70 | Ø 1,02 typ. (HTSW-footprint als vervanger) | in orde |
| TSW-lead style voor post C 13,56–15,93 | BOM: **TSW-1xx-20** (C = 25,91) | **`-17`: C = 15,75** (0,620"), de enige in het venster | BOM fout → I-1. Insteek 6,69 mm nominaal, 6,19 mm bij +0,5 mm (`test_bottom_entry_pins_reach_into_the_socket`) |
| TSW-staart onder de vermogensprint | ~3 (ASSUME) | 21,08 − 15,75 − 2,54 = **2,79**, steekt ~1,2 mm uit | beter dan aangenomen |
| Pin 1 | — | BCS: "1st position points up on top view" (noot 6); geen polariteitssleutel bij `-BE`. TSW: geen merkteken | pin 1 volgt uit de tekening, niet uit het onderdeel |

**De doorvoer in de controller** (boring 1,0 voor een vierkante post van 0,64 mm, diagonaal 0,905): 0,18 mm speling op de vlakke kant en 0,05 mm op de diagonaal. Bij 2° scheefstand over ~7,5 mm post loopt de punt ~0,26 mm uit. Het gat werkt dus als geleider, niet als vrije doorvoer.

**A-2, kandidaten** (LCSC, 16-12; alle drie dezelfde tekening):

| Onderdeel | LCSC | Voorraad | Prijs/st |
|---|---|---|---|
| Hanbo SATA-019M-15PS1BY | C56202643 | 104 | $0,40 |
| JXTCONN JXT-SATA01-GS15P | C56241961 | 104 | $0,42 |
| XUNPU SATA-01G-15BWZ-Z265 | C55587389 | 84 | $0,39 |

Footprint volgens die tekening:
- 15 gaten Ø 0,80 op een steek van 1,27;
- 2 pennen Ø 1,60, 25,40 uit elkaar;
- lichaam 29,40 breed (≤ 42), op ~0,7 mm van de gatranden van H1/H2.

De placeholder heeft 15 SMD-pads en andere pengaten, en past dus op geen van de drie.

**A-5 in detail:**

| Ref | Ontwerp | Tekening | Bron |
|---|---|---|---|
| J601 PZ1.27-1x5P | boring 0,65, pad 1,0, steek 1,27 | aanbevolen Ø 0,65, steek 1,27 | Hanxia-tekening p. 1 |
| PS401 B2412S-1WR3 | steek 2,54, boring 1,0; 1 SYS_GND, 2 AUX24_MOD, 3 ISO_DGND, 4 12V_ISO | 2,54, Ø 1,0; 1 −Vin, 2 +Vin, 3 −Vout, 4 +Vout | YLPTEC rev A2.1 p. 4 |
| U403 R-78E (DNP) | 1 AUX24_MOD, 2 SYS_GND, 3 3V3_SYS_REG; steek 2,54, boring 1,0 | 1 +Vin, 2 GND, 3 +Vout; pin 0,50 × 0,25 | RECOM R-78E-0.5 rev 9/2025 p. 3 |

## 3. Maakbaarheid bij 2 oz / 1 oz
JLCPCB-bronnen, gelezen 16-12:
- https://jlcpcb.com/capabilities/pcb-capabilities
- https://jlcpcb.com/help/article/jlcpcb-copper-weight (bijgewerkt 10-11-2026)

De minima zijn gemeten in de print (pcbnew), met een DRC-sweep per laaggroep met verhoogde afstandsregels.

| Regel | JLCPCB | Vermogensprint (gemeten) | Controller (1 oz, 2 lagen) | Uitslag |
|---|---|---|---|---|
| Spoorbreedte buitenlaag | 2 oz: **0,16** (artikel en tabelrij "2 oz"); tabel elders 0,15; een oudere FAQ "> 8 mil" (0,2) | **0,15**: 102 segmenten op F.Cu, 30 op B.Cu (ingeknepen bij fijne pads) | 0,15 (1 oz-regel 0,10) | **vermogensprint: onder 0,16** |
| Afstand buitenlaag | idem 0,16 | **0,150**: 12 plekken < 0,16, 115 < 0,17, 349 < 0,20 (incl. pad-pad binnen U502, VSSOP-8) | ≥ 0,20 overal | **vermogensprint: onder 0,16** |
| Afstand en breedte binnenlaag 1 oz | 0,09 | 0,15 (In2), 0 plekken < 0,16 | — | in orde |
| Via (boring/pad) | ≥ 0,15 / 0,25, pad ≥ boring + 0,1 | 0,25/0,5 (237×), 0,4/0,8 (100×) | 0,3/0,6 (99×) | in orde |
| Annular ring meerlaags 2 oz | "≥ 0,254" (niet duidelijk of dit voor via's geldt) | via's 0,125 en 0,2; PTH-pads min. 0,35 | via 0,15; PTH min. 0,175 (J601) | **vragen bij de offerte** |
| Soldeermasker tussen pads | 2 oz: min. padafstand 0,20 voor een maskerdam (1 oz: 0,10) | U502: 0,15, dus geen dam (brugrisico bij het solderen) | in orde | assemblagerisico, geen fabricageblokkade |
| Koper tot rand | ≥ 0,2 | 0,5 | 0,5 | in orde |
| Pours tot vreemd koper | — | ≥ 0,3 op de buitenlagen | ≥ 0,25 | in orde |

**F-3.** De vermogensprint is getekend met de 1 oz-regels (0,15 / 0,15), maar moet in 2 oz buitenkoper gemaakt
worden. JLCPCB's eigen pagina's spreken elkaar tegen (0,15, 0,16 of 0,2). Met 132 segmenten en 12 afstanden onder
0,16 is dat een **fabricageblokkade**, tot een van de volgende twee is gedaan:
- JLCPCB bevestigt de Gerbers schriftelijk bij 2 oz (DFM-controle in de offerte);
- de print wordt opnieuw gerouteerd met buitenlaagregels voor 2 oz.

**Haalbaarheid van herrouteren (scratchpad-sweep, niet in de repo).** Dezelfde generator, met tijdens het routeren
een afstand van 0,185–0,215 mm (`ROUTE_MARGIN` 0,035–0,065):

| `PACK_MARGIN` | `ROUTE_MARGIN` | Afstand tijdens routeren | Open verbindingen (DRC) |
|---|---|---|---|
| 0,375 | 0,035 | 0,185 | 4 |
| 0,375 | 0,050 | 0,200 | 8 |
| 0,375 | 0,065 | 0,215 | 14 |
| 0,40 | 0,050 | 0,200 | 14 |
| 0,35 | 0,050 | 0,200 | 28 |
| 0,35 | 0,065 | 0,215 | 28 |

Geen van de zes routeert volledig. De huidige plaatsing routeert alleen bij 0,165 (HW-015 §2). Een paar extra
sweeppunten lossen F-3 dus niet betrouwbaar op.

De structurele ruimte voor 2 oz-regels zit dus in dezelfde herplaatsing die F-1 en F-2 al nodig maken.

## 4. Footprints, pinouts, oriëntatie en mechanische interfaces
**Pinout (A-7).** Per pad is het net in de print vergeleken met de pinfunctie in de datasheet. Ook de behuizing, de
steek en de pin-1-markering zijn gecontroleerd.

Vermogensprint, alle in orde:
- U101 UCC27511, U201 INA181A2, U202 TLV9064, U203 TLV9062 (DNP);
- U401 TPS70933, met zwevende EN (toegestaan: interne stroombron);
- U501 TLV1704, inclusief de polariteit van de comparatoren;
- U502 SN74LVC1G74, U503 74LVC1G11;
- Q101/Q102 IPT012N08N5: pin 1 gate, 2–8 source, tab drain;
- RS101 BVS (Kelvin-taps), D501 BAT54S, DZ101, D101 (bidirectioneel), LED501.

Controller, alle in orde:
- U601 STM32C031K6T6, alle 32 pinnen (SWD op PA13/PA14, USART1 op PA9/PA10/PA12, ADC-kanalen);
- U301 CA-IS3742LN (uitgangen default laag, dus de RS-485-driver staat uit bij spanningsverlies op de celzijde);
- U302 SP3485, U402 TPS70933, PS401, D401, F401, LED601/602, J601.

**Uitlijning tussen de printen** (pcbnew, beide printen in dezelfde coördinaten): J701A/B en J702A/B hebben 26/26
pads op exact dezelfde positie, met hetzelfde net en een boring van 1,0. Staandergaten H1–H4 vallen samen. De
torengaten A/B (Ø 13,0) en de randuitsparing L (r 6,5) liggen boven J101/J102/J107.

**Assemblagecontroles bij JLCPCB (klasse C, geen printwijziging).** De CPL bevat de ruwe KiCad-rotaties.
Controleer pin 1 in de DFM-preview voor:
- SOT-23(-5/-6): U101, U201, U401, U402, U503, D501;
- SOIC, TSSOP, VSSOP en LQFP: U202, U301, U302, U501, U502, U601;
- HSOF: Q101/Q102;
- dioden: DZ101, D401.

Hoogste risico: **de KT-0603-LED's.** De datasheet nummert pin ① als **anode**, KiCad pad 1 als kathode. Het
kathodemerk moet op pad 1 van LED501, LED601 en LED602.

PS401 is THT in de CPL. Het oorsprongpunt is pin 1, niet het midden van het lichaam.

**Zeefdruk.** PS401 heeft alleen een vierkante pad als pin-1-merk, J303 heeft geen zeefdruk. Beide meenemen bij de
herplaatsing.

**Opmerkingen zonder printwijziging:**
- J303 gebruikt SATA-voeding voor RS-485, AUX24 en HEARTBEAT (HW-010 §2a). Een echte pc-voedingskabel zet 12 V op
  HEARTBEAT. Gebruik alleen de gemarkeerde systeemkabel (B-8).
- De Kelvin-sporen van RS101 lopen op F.Cu onder het shuntlichaam, alleen geïsoleerd door het masker. Het risico
  is een meetfout, geen veiligheidsprobleem (C-10).
- D302/D303 (DNP) zijn unidirectioneel getekend. Bij bestukken een CA-type kiezen.

## 5. Design for Rework: laatste beoordeling
Vraag: kunnen plausibele ontwerpfouten zonder nieuwe print worden gecorrigeerd? Uitgangspunt is HW-015 §4 (17
scheidingspunten, 39 testpads, 6 DNP-groepen), getoetst aan de bevindingen van deze review.

| Plausibele fout | Herstel zonder nieuwe print? | Hoe |
|---|---|---|
| Verkeerde pinout van een IC | ja, maar niet nodig: geen fout gevonden (§4) | dead-bug of draad; elke MCU-lijn heeft een serieweerstand (R3) |
| Verkeerde LED- of diode-oriëntatie bij assemblage | ja | omdraaien (0603, SOD-123, SMA) |
| Comparatordrempels, tripvertraging, POR, /CLR | ja | weerstanden en C527/D502/R529/C509 (B-1, B-6) |
| Gate-ringing | ja | R101/R102 verhogen, snubber R104/C103 (B-2, C-8) |
| LDO-keten te warm | ja | U403 (DNP, pinout gecontroleerd, §2) |
| Fout signaal tussen de printen | ja | serieweerstanden aan de vermogenskant, J603 reserve-I/O |
| **BCS-socket past niet (F-1)** | **alleen met verlies van een eis**: de TSW-pinnen direct in de controller solderen (de 1,0-gaten zijn gemetalliseerd en aan het net). Elektrisch werkt dat, maar de stack wordt permanent en de controller is niet meer los te testen (HW-008, HW-012 §4) | daarom een blokkade, geen B |
| **SATA past niet (F-2)** | **alleen provisorisch**: een draadstaart op de SMD-pads | geen montage of trekontlasting, niet voor 13 vrij te geven sets |
| **0,15 mm bij 2 oz (F-3)** | nee: een geëtst spoor of een kortsluiting tussen buitenlaagsporen is per print te repareren, maar niet als serieprobleem | blokkade |
| Koper en via's onder de FET's, kortsluiting in In1/In2 | nee | klasse 1 (HW-008 §2), ongewijzigd |
| Geen maskerdam bij U502 | ja | brug wegnemen met litze en flux |

**Conclusie DfR.** De elektrische functie is goed corrigeerbaar. De drie blokkades zijn juist de fouten die niet
herstelbaar zijn zonder een eis op te geven. Dat is de reden voor het NO-GO.

## 6. Bestelkosten 15 vermogensprints + 15 controllers
Model: `bom_rc2.order_cost()`, test: `test_order_cost_for_15_plus_15`.

Bronnen:
- onderdelen uit de JLCPCB-snapshot van 16-12, alleen de regels die JLCPCB plaatst;
- assemblagetarieven van https://jlcpcb.com/help/article/pcb-assembly-price (bijgewerkt 22-10-2026, gelezen 16-12).

| Post | Vermogensprint × 15 | Controller × 15 | Bron |
|---|---|---|---|
| Onderdelen (JLCPCB) | 128,34 | 56,03 | snapshot. De twee IPT012N08N5 zijn $57,57 |
| Assemblage: setup + stencil | 9,71 | 9,71 | tarief |
| Extended parts ($3,07 per regel) | 12 × = 36,84 | 9 × = 27,63 | tarief (ASSUME per unieke regel) |
| Soldeerpunten ($0,0016) | 324 × 15 = 7,78 | 140 × 15 = 3,36 | tarief; punten = pasta-pads van geplaatste onderdelen |
| PS401 handsolderen | — | 4,56 | tarief |
| **Bekend subtotaal** | **182,67** | **101,29** | **284 USD** |
| Kale printen | 60–120 (ASSUME) | 5–15 (ASSUME) | geen bronprijs: de offertepagina versleutelt haar verzoeken |
| Verzending (één zending) | 30–45 (ASSUME) | | |
| **Totaal** | | | **379–464 USD** ≈ €353–432 (ECB 1,0733, 15-12) |
| Met 21 % btw (> €150, geen IOSS) | | | ≤ 561 USD ≈ €523, plus de afhandelingskosten van de vervoerder (DHL 2 %, min. €16,50) |

**Niet in het bedrag:**
- de onduidelijke JLCPCB-post "pre-reflow soldering" ($0,016 per punt, tot +$124 als die geldt);
- handonderdelen zonder bronprijs: Samtec TSW-17/BCS (BCS-113-L-D-PE: $4,07/st bij 10, DigiKey 14-12), SATA
  ($0,40/st), banaanbussen, torens en bruggen;
- minimale afnamehoeveelheden.

**Economic assembly** accepteert alleen "standaard" opbouwen. Of 2 oz / 1 oz daaronder valt, staat er niet. Standard
assembly vraagt ≥ 70 × 70 mm, dus een paneel met randen.

**Exacte prijs:** offerte op jlcpcb.com met de Gerbers, voor 4 lagen 2 oz / 1 oz, 15 st (I-4).

## 7. Strikte scheiding
**Fabricageblokkades (de kale print is anders niet bruikbaar zonder een eis op te geven):**

| # | Wat | Nodig om te sluiten |
|---|---|---|
| F-1 | J702A/B: footprint zonder de BCS-`-D-PE-BE`-staartrijen (7,6 mm). J702A past dan niet meer op zijn plek, dus J701A/B verschuiven mee | **Vincent:** de BCS-footprinttekening (gat en pad van de staarten) aanleveren, of besluiten voor de terugval van HW-012 §4. **Claude:** footprint, herplaatsing van de kolom op beide printen (uitlijning blijft getest), herrouteren |
| F-2 | J303: SMD-placeholder, leverbaar is alleen THT | **Vincent:** onderdeel kiezen (§2, A-2). **Claude:** THT-footprint volgens de tekening, herrouteren van de controller |
| F-3 | Vermogensprint: 0,15 mm spoor en afstand op de buitenlagen bij 2 oz | herrouteren met buitenlaagregels ≥ 0,16 (liefst 0,2), of een schriftelijke JLCPCB-bevestiging. Samen met F-1 in dezelfde herplaatsing |

**Inkoop vóór de bestelling (geen printwijziging):**

| # | Wat |
|---|---|
| I-1 | BOM: TSW-107/106-**17**-L-D in plaats van `-20` (`STACK_MPN` in `lc200_rc2.py`, gaat mee met F-1) |
| I-2 | Voorraad opnieuw ophalen vlak voor de bestelling (`bom_rc2.py --fetch`) |
| I-3 | Banaanbus ≥ 30 A en torendraad (M6 × 0,75 of M5 bovenin, §2 A-4) |
| I-4 | JLCPCB-offerte: 2 oz / 1 oz, annular ring van de via's, economic of standard assembly, prijs |

**Pas tijdens de prototypekwalificatie (blokkeert de bestelling niet):**
- C-1 t/m C-9 uit HW-015 §7.3, ongewijzigd;
- C-10: Kelvin-sporen onder RS101 (§4);
- C-11: BCS-insteekdiepte en scheefstand met echte TSW-17 en BCS (minimum niet op de tekening);
- C-12: PS401-hoogte aan één exemplaar;
- C-13: soldeerbruggen bij U502 (geen maskerdam bij 2 oz);
- C-14: oriëntatie van de LED's en IC's in de eerste geassembleerde sets (KT-0603, §4).

**Herstelbaar via rework:** B-1 t/m B-7 uit HW-015 §7.2, plus B-8: systeemkabel gemarkeerd, nooit een pc-voeding
(§4).

## 8. Fabricagepakket en regressie
**Correctie in deze review: het jobbestand.** De printen hebben geen KiCad-stackup, dus kicad-cli schreef 0,035 mm
op alle lagen en "rev?". Wie op het pakket afgaat, zou 1 oz bestellen, en dat is voor 28 A te krap (HW-015 §3).
- `fab_rc2.py` schrijft nu 0,070 / 0,035 / 0,035 / 0,070 (vermogensprint), 0,035 / 0,035 (controller) en revisie
  RC2 (`test_fab_rc2.py`);
- de Gerbers zelf zijn op de datum na identiek aan `b245fe2` (diff van alle lagen en boorbestanden).

**Pakket** in `hardware/lc200/kicad-rc2/fab/{power,controller}/`:
- Gerbers, boorbestanden en het jobbestand;
- BOM, CPL en assemblagetekeningen;
- de CPL is alleen bovenzijde (`test_cpl_is_top_side_only`).

Het pakket is **niet vrijgegeven** (§9).

**Nieuwe tests:**
- `test_fab_rc2.py`: koper in het jobbestand, alleen bovenzijde;
- `test_bom_rc2.py`: `test_unit_price_picks_the_break`, `test_order_cost_for_15_plus_15`;
- `test_stack_study.py`: TSW-17 is de enige lead style in het venster.

**Regressie (`tools/check_all.sh`):**

Uitslag op `dce27cb` (16-12-2026), vastgelegd in `docs/sync/results/`:

| Controle | Uitslag |
|---|---|
| pytest | 483 passed, 3 xfailed |
| ruff check + format | schoon |
| generator reproduceert de KiCad-bestanden | ja |
| ERC: rev A, RC2 vermogensprint, RC2 controller | elk 0 fouten, 0 waarschuwingen |
| DRC + pariteit: rev A, RC2 controller, RC2 vermogensprint | elk 0 overtredingen, 0 open, 0 footprintfouten |

De DRC toetst aan de regels in de print zelf (0,15 mm). De 2 oz-regels van JLCPCB vallen daarbuiten: zie §3 (F-3).

## 9. Advies
**GO voor fabricage** van 15 vermogensprints en 15 controllers (strategie 15 → 2 → 13), na sluiting van de
blokkades (§10). Vincent besloot op 16-12 dat de correcties beperkt blijven tot bewezen problemen.

Er staat één stap vóór de bestelling, en die hoort bij het bestellen zelf: **de Gerbers laten beoordelen door
JLCPCB** in de offerte (4 lagen, 2 oz / 1 oz, 15 st). Keurt JLCPCB de 0,15 / 0,15 mm op de buitenlagen af, dan wordt
F-3 weer een blokkade en volgt een herroutering met strengere regels. Pas daarna wordt er besteld, en alleen met
Vincents expliciete opdracht.

**Akkoord Vincent (16-12, avond):** GO voor fabricage onder voorbehoud van de JLCPCB-acceptatie. Geen nieuwe
ontwikkelopdracht. Vóór de bestelling staan nog:

1. **Bestelpakket en JLCPCB-offerte met DFM-beoordeling van de Gerbers** (I-4, F-3).
2. **Fysieke controle van de SATA-pinout aan een echt exemplaar** van C56202643. De sleutelkant van P1 is nu
   afgeleid uit het KiCad 3D-model van een ander merk (Amphenol 10029364). Dat is geen onafhankelijk bewijs van de
   elektrische pinout. Dit is een **orderstop**, geen kwalificatiepunt: een gespiegelde pinout is niet met rework te
   herstellen. Controle: de sleutel (L-vorm) zit aan de kant van P1. Op de controller ligt P1 aan de kant van H2
   (x = 33,89, net RS485_A), zie `*_polarity.csv` en de assemblagetekening.
3. **Fabricageakkoord van Vincent.**

**Geplande besteldatum: 16-01-2027** (Vincent, 16-12). De ontwikkelfase LC200 RC2 is afgesloten (`HANDOVER.md`).

**Opmerkingen bij de handmontage** (Vincent, datasheetcontrole CES):
- Het CES-insteekvenster 2,62–4,06 mm is bevestigd.
- Samtec vermeldt beperkte compatibiliteit met loodvrije soldeerprocessen. Bij het handsolderen van J702A/B houden
  we daar rekening mee: korte contacttijd en geen reflow. De precieze grens staat in de Samtec-datasheet (VERIFY bij
  de montage).
- Is de insteekmarge in de praktijk te krap (C-15), dan kunnen we dat mechanisch corrigeren met dunne
  afstandsringen onder de standoffs. Daarvoor is geen nieuwe print nodig. Tot 10,5 mm tussenruimte blijft de
  insteek ≥ 2,96 mm (`test_low_profile_socket_under_the_controller`).

**Kosten per complete module:** $530–615 / 15 = **$35,33–41** exclusief btw, voor twee printen met de genoemde
onderdelen. Daar zitten de banaanbussen, torens en bruggen (I-3) nog niet bij.

*Eerste advies (vóór §10), als historie:* NO-GO, om F-1, F-2 en F-3.

## 10. Afsluiting van de blokkades (16-12-2026, na akkoord Vincent)
Opdracht: alleen de bewezen problemen sluiten. Architectuur, mechanische interfaces en rework-voorzieningen blijven
gelijk. Geen optimalisatie.

| # | Besluit | Uitvoering | Bewijs |
|---|---|---|---|
| F-1 | **Samtec CES-107-01-S-D / CES-106-01-S-D** (low-profile female header, 5,08 mm) aan de **onderzijde** van de controller. Op de vermogensprint **TSW-107-07-L-D / TSW-106-07-L-D** (post 5,84) | Geen enkele printwijziging: het gatenpatroon (2,54, boring 1,0) en alle posities blijven gelijk. Alleen MPN en notitie veranderen in schema, BOM en print. Demontabel: de controller gaat recht omhoog los | `test_low_profile_socket_under_the_controller`: insteek 3,46 mm (2,96–3,96 bij 10 ± 0,5) binnen het CES-venster 2,62–4,06 (Samtec F-226); lucht boven het TSW-lichaam 1,88 mm |
| F-2 | **Hanbo SATA-019M-15PS1BY** (LCSC C56202643, 104 op voorraad, $0,40) | THT-footprint volgens de tekening (rev A4): 15 × Ø 0,75 op 1,27, pennen Ø 1,60 op 25,40. Voorkant **2,80 mm over de rand** (besluit Vincent: ~2,5), zodat de oren 0,30 mm vrij blijven van de M3-kop van H1/H2. Controller opnieuw gerouteerd | DRC/pariteit 0/0/0; P1 (RS485_A) aan de sleutelkant |
| F-3 | Geen strengere regels vóór de JLCPCB-beoordeling (Vincent: JLCPCB specificeert 0,15 / 0,15 voor vier lagen 2 oz; de 0,16 geldt voor twee lagen) | Geen printwijziging | **I-4:** DFM-beoordeling van de Gerbers in de JLCPCB-offerte |
| F-4 | LED-polariteit expliciet in het assemblagebestand | `fab_rc2.py` schrijft `*_polarity.csv`: per gepolariseerd onderdeel het kathode- of pin-1-pad in CPL-coördinaten, met het net | `test_cpl_rotation_puts_the_cathode_on_the_cathode_copper` (LED501/601/602, DZ101, D101, D401), `test_led_and_diode_polarity_nets` |

**Waarom F-1 zo, en niet anders** (onderzocht vóór een herindeling, zoals Vincent vroeg):

| Optie | Past op de huidige posities? | Kosten 15 sets (onderdelen) | Uitslag |
|---|---|---|---|
| Samtec BCS-`-D-PE-BE` (footprintblad 2, rev B: staarten Ø 0,71 op ±3,81, doorvoer Ø 1,02 NPTH) | nee: J701/J702 schuiven +1,2 en +4,05 mm op beide printen | ≈ $122 | afgewezen: herindeling van beide printen |
| Samtec BCS-`-D-DE-BE` | posities wel | — | niet maakbaar: 0,25 mm tussen de gaten |
| Mill-Max 5350 (los per post, 26 per set) | ja | ≈ $339 | afgewezen door Vincent: onevenredig duur |
| **Samtec CES-1xx-01-S-D + TSW-1xx-07** | **ja** | **$145** | **gekozen**: het enige low-profile type met een gepubliceerd insteekvenster |
| Generieke H5,0-socket (C55160386 / C42163126) + XFCN-pinheader | ja | ≈ $10 | alternatief na meting aan monsters: de insteekdiepte is niet gepubliceerd (VERIFY) |
| Samtec SLW (4,57) | ja | — | venster 2,16–2,92 is smaller dan de tolerantieband |
| standaard 8,5 mm / Harwin M20 7,5 mm | ja | — | raakt het TSW-lichaam |

**Kosten aangevuld** (`bom_rc2.hand_parts_cost`, `test_hand_parts_for_15_sets`): handonderdelen met bronprijs voor 15
sets **$150,94**:
- CES $113,57;
- TSW-07 $31,41;
- SATA $5,96.

Handwerk: 69 soldeerpunten per set (eigen werk). Totaal met §6: ≈ $530–615 exclusief btw. Nog zonder bronprijs: de
banaanbussen, torens en bruggen (I-3).

**Controllerroutering.** Na de THT-SATA is gesweept over `passes` = 20…80. Alleen 50 routeert volledig (de rest
1–3 open). Freerouting met `-mt 8` geeft bij herhaling niet steeds hetzelfde (in de repo opnieuw: 1 en 3 open). Het
gecommitte `lc200_ctrl.kicad_pcb` is dus het artefact (de sweepuitkomst, DRC 0/0/0), net als bij de vermogensprint
(HW-015 §2, D-2). De vermogensprint is niet opnieuw gerouteerd: alleen de velden MPN en Note van J701A/B zijn
veranderd.

**Nieuwe kwalificatiepunten:**
- C-15: insteek en uittrekkracht van de CES/TSW-07-verbinding op de eerste twee sets. Bij 9,5 mm resteert 0,10 mm
  tot de bodem.
- C-16: de SATA-stekker op de overstekende connector, en de trekontlasting via de gesoldeerde board-lock-pennen.

**Regressie na de afsluiting** (`tools/check_all.sh` op `04c0b4f`, vastgelegd in `docs/sync/results/`):

| Controle | Uitslag |
|---|---|
| pytest | 488 passed, 3 xfailed |
| ruff check + format | schoon |
| generator reproduceert de KiCad-bestanden | ja |
| ERC: rev A, RC2 vermogensprint, RC2 controller | elk 0 fouten, 0 waarschuwingen |
| DRC + pariteit: rev A, RC2 controller, RC2 vermogensprint | elk 0 overtredingen, 0 open, 0 footprintfouten |

**Definitief fabricagepakket** (`hardware/lc200/kicad-rc2/fab/{power,controller}/`, gegenereerd uit `2a6e2db`). Per print:
- Gerbers, boorbestanden en het jobbestand (2 oz / 1 oz, revisie RC2);
- JLCPCB-BOM en -CPL;
- `*_polarity.csv`;
- assemblagetekeningen.

Machinaal geplaatst: 91 (vermogensprint) en 37 (controller), handmontage 11 en 4.

Het pakket is vrijgegeven voor de JLCPCB-offerte en de DFM-beoordeling, **niet** voor een bestelling zonder Vincents
opdracht.
