# HW-013 — LC200: LOAD/BYPASS met één print (brainstorm, 14-12-2026)

Status: **architectuur vastgesteld (besluit Vincent 14-12, §8).** J107 en de modecontrole zijn ingevoerd. De plaatsing volgt bij de herplaatsing. Geen architectuurwijzigingen meer, alleen nog componentselectie, plaatsing, routing, mechanische verificatie en kwalificatie. *Stackhoogte en koeling na de proefpassing: HW-014 (15-12).* Aanleiding: overleg tussen Vincent en
ChatGPT ("Universal LOAD/BYPASS Configuration"). De modus wordt spanningsloos gekozen, met mechanische aansluitingen.
Geen relais, geen extra FET's.

## 1. Het voorstel: geschoven aansluitposities
Vier posities, interleaved: 1 PWR_A, 2 PWR_B, 3 RES_LO, 4 RES_LO. In LOAD wordt de cartridge op 1–3 gemonteerd, in
BYPASS op 2–4.

**Elektrisch klopt het.** De weerstand tussen PWR_B en RES_LO staat parallel aan de schakelaar (RES_LO – Q101 – shunt
– Q102 – PWR_B).

**Mechanisch past het slecht bij de echte cartridge:**
- **De twee aansluitingen van het weerstandspaar zitten aan de twee uiteinden van de print** (draden op y 4,0 en
  78,5, 60 mm lichaam ertussen). Ze zitten niet naast elkaar.
- Positie 3 en 4 zijn allebei RES_LO, dus aan het B-einde verandert er niets. Alleen het **A-einde** kiest tussen
  PWR_A en PWR_B.
- Dan moet er **PWR_B-vermogenskoper naar het A-einde** van de print. Dat is de kant van het PWR_A-vlak. PWR_B
  zit nu aan de andere helft (kanaal en pocket bij de FET's). Twee volstroomvlakken door elkaar heen op 4 lagen
  maakt het routingprobleem (RA-002 M3) groter.
- **De print verschuiven kan niet.** De staandergaten staan vast op de inserts van de beugel. Wel kun je de
  A-draad naar een andere pad buigen: de draden soldeert Vincent zelf.
- **In BYPASS is RES_LO nog steeds de uitgang van de keten.** Ook dit voorstel heeft dus een externe RES_LO-aansluiting
  nodig (punt 4 in het voorstel). PWR_A en J101 zijn dan dood koper.

## 2. Eenvoudiger: dezelfde schakeling met een brug
> **Vervangen door §4a (banaanbrug).** De strip of kabel op J101/J102 en J107 als draadpad gelden niet meer. Het
> elektrische principe hieronder blijft.

Elektrisch is "R tussen PWR_B en RES_LO" hetzelfde als **"R blijft tussen PWR_A en RES_LO, en PWR_A wordt met
PWR_B verbonden"**. Dat verbinden kan met een **brug tussen J101 en J102.** Die twee zijn al M6, op 16 mm van
elkaar.

```
LOAD (standaard, geen brug)              BYPASS (brug J101–J102)
in J101 ── R 0,6Ω ── RES_LO ── FET+shunt ── J102 uit     in J101═J102 ──┬── R 0,6Ω ──┬── J107 uit
                                                                        └─ FET+shunt ┘   (RES_LO)
```

Op de print verandert dan **alleen één ding: J107**. Dat is een extra draadpad op de RES_LO-strip, tussen J104 en
J106.
- Voetprint: dezelfde als J103–J106 (gat 2,5, pad 6, 2,5 mm²).
- Plaats: (25; 78,5), met 7,5 mm tot J104/J106. Het is hetzelfde net, dus de pads mogen elkaar raken.
- Buiten de R1-ringen.
- Voor 4–6 mm² kan de pad groter (Ø 8): hij overlapt dan J104/J106, maar dat is hetzelfde net.

De brug is een stuk van de Legrand-rail van 12 × 4 mm die al op de lijst staat (twee gaten, 16,1 mm hart op hart).
Een korte kabel van 6 mm² met twee M6-ogen kan ook.

![Eerste proefpassing (vervangen door §4a): brug op J101/J102, J107 als draadpad](img/hw013-bypass-fit.png)

*Proefpassing:*
- frame en vermogensprint (werkkopie, nog met de oude J701-header);
- de brug met moeren hoog: 14 mm boven de print, in een tussenruimte van 21 mm;
- de brug gaat erop vóór de controller (dezelfde montagevolgorde als RA-002 M6).

## 3. Antwoorden op de vragen uit de brainstorm
| Vraag | Antwoord |
|---|---|
| Interleaved posities elektrisch correct? | Ja, maar posities 3 en 4 zijn hetzelfde net. Alleen het A-einde kiest. |
| Met bestaande cartridge en beugel? | Verschuiven kan niet (staanders op de inserts). Draad ombuigen kan, maar vraagt PWR_B-koper aan het A-einde. **De brug-variant raakt cartridge en beugel niet.** |
| RES_LO extern toegankelijk? | J107, een derde banaanaansluiting op de RES_LO-strip aan het B-einde (§4a). |
| Zelfde print voor beide modi? | Ja. Alleen de brug en de aansluiting verschillen. |
| Vermogenskoper | LOAD: ongewijzigd. BYPASS: dezelfde vlakken. De ketenstroom loopt J102 → FET's → RES_LO-pocket → J107, en de RES_LO-strip moet de volle stroom naar J107 voeren (meenemen in de koperberekening van RA-002 M4). |
| Shunt | LOAD: modulestroom. BYPASS: alleen de FET-tak. |
| Spanningsmeting | V_A, V_DA en V_B gaan al naar de ADC. In BYPASS is V_A = V_B, en V_A − V_DA is de spanning over R. Die geeft de weerstandsstroom (R gekalibreerd, met TCR). |
| Topologie herkennen | Met de bestaande metingen, in een stroombegrensde precheck. Met de FET uit is in LOAD de stroom 0 en V_A − V_B gelijk aan de bron. In BYPASS loopt de stroom door R, is V_A = V_B en V_DA ≠ V_A. Geen extra hardware. |
| Thermisch | In BYPASS geleiden de FET's het grootste deel van de tijd. De FET-temperatuur (kwalificatie, RA-002 M5) weegt zwaarder. R dissipeert alleen als hij is ingevoegd. |
| Spanning over de open schakelaar | BYPASS: min(bron, I × R) ≤ 16 V. Zie §4b (gecorrigeerd na de audit). |
| Nog eenvoudiger? | Ja: de banaanbrug (§4a). |
| Meerkosten per module | Print: geen extra oppervlak. Hardware: **één extra ≥ 30 A-banaanbus** (O-21), **drie messing torens** en één banaanbrug. De bus is de grootste post. Er is nog geen part gekozen, dus geen prijs. De eerdere "< € 1" gold voor de draadpad-variant en is vervallen. |

## 4. Systeemkant (hoofdcontroller, geen modulehardware)
- In BYPASS **voegt** een lokale trip, UVLO of heartbeat-verlies de weerstand **in**. De kring wordt niet onderbroken.
  Volledig afschakelen blijft de taak van de centrale afschakeling.
- **Een volledig overbrugde serieketen mag de bron niet kortsluiten.** Dat vangen we af met toegestane configuraties,
  een minimale actieve weerstand of een vaste serieweerstand, centrale stroombegrenzing en de precheck. De 51 A-trip
  per module is alleen het laatste vangnet.
- In serie de modulestromen niet optellen. In parallel wel: de som vergelijken met de centrale meting.

## 4a. Holistisch: de banaanbrug (Vincent 14-12)
Dit sluit aan op wat al besloten is:
- **ADR-0007 en ADR-0009:** de module-aansluitingen zijn **4 mm-banaanbussen, op de PCB geschroefd**, met Kelvin-meting
  vanaf de contactkraag. Dat zijn de bestaande net ties VS_A en VS_B.
- De rating is ≥ 30 A continu: de module trekt maximaal 28,0 A DC / 39,6 A piek.
- De gezamenlijke hoofdstroom loopt nooit via 4 mm, maar via busbars.
- J101 en J102 zijn daarom al M6-gaten.

De brug wordt dan een **standaard 4 mm-dubbelstekker (kortsluitbrug)**. Die bestaat al, kost bijna niets, is zonder
gereedschap te wisselen en heeft bovenop een stapelbus voor de aanvoerkabel.

**Wat ik heb ingevoerd (schema en controle):**
- **J107 (RES_LO)** als derde banaanaansluiting, met dezelfde footprint als J101/J102 (M6-pad, onderdeel open, O-21).
- `config_modes.py` met de test `test_config_modes.py`, die de topologie per brugpositie uitrekent:
  - geen brug, in A en uit B: **LOAD**, R en SW in serie;
  - brug A–B, in A/B (gestapeld) en uit L: **BYPASS**, R ∥ SW;
  - **alleen A–B ligt op de brugsteek (19,05 mm, VERIFY op de brug die Vincent heeft).** B–L ligt ver uit elkaar.
    Een brug over B–L zou de schakelaar kortsluiten en daarmee de lokale trip uitschakelen. **Dat kan dus
    geometrisch niet.**
- Voorgestelde posities voor de herplaatsing:
  - A op de plaats van J101 (32,5; 24,5);
  - B op 19,05 mm in de richting van de huidige J102;
  - L op de RES_LO-strip (25; 73, verschoven, §4b).

**De stack:** de aansluitingen moeten bereikbaar zijn als de controller erop zit.
- **Concept:** een **messing M6-zeskantafstandsbus** per aansluiting, van de vermogensprint tot de onderkant van de
  controller (20 mm), met de 4 mm-bus erop. De kraag van de bus zit in het gat van de controller (§4b).
- De controller rust **niet** op de torens, maar blijft op zijn eigen staanders. De insteekkracht gaat via de toren
  naar de vermogensprint en de beugel, niet via soldeer. Dat lost ook RA-002 M6 op (bouten onbereikbaar onder de
  controller).
- De stroom loopt door de toren, niet door controllerkoper.
- Tussenruimte: 20 mm, gekozen door Vincent (§4b).

![Concept na de audit: torens van 20 mm, kraag in het controllergat, SYS-kant blauw, deksel met gaten](img/hw013-banana_iso.png)
![Zijaanzicht: de B-toren valt in de barrièrezone van de controller](img/hw013-banana_side.png)

**De proefpassing laat één knelpunt zien: de hoogte.**
- De balk van de brug zit op ~56 mm (kraag 5 mm boven de controller, ASSUME), dat past.
- **De stapelstift (~22 mm, geschat uit de foto) steekt door het deksel op 70 mm.** Ook een aanvoerkabel van boven
  past niet onder het deksel.
- Oplossingen:
  - **gaten in het deksel boven de torens.** Het deksel wordt dan een **patchpaneel**, en dat past bij het
    patchkabelconcept voor nPmS (ADR-0010);
  - of een brug zonder stapelstift.
- **Maten die Vincent aan zijn brug kan meten:** de pinafstand, de hoogte van balk en stift, en de diameter van de
  pinnen.

**Grenzen (hoofdcontroller):**
- in BYPASS draagt de module de volle ketenstroom, dus **ketenstroom ≤ 28 A DC** (ADR-0007, banaanrating). Dat
  geldt ook voor de **brug zelf**: de stapelbus en één brugpin voeren de volle ketenstroom. De brug valt dus onder
  TS-LC-04/08 (geverifieerde rating ≥ 30 A, kwalificatie). Een hobbybrug zoals op de foto kan dat niet zomaar.
- de bron blijft ≤ 16 V DC / 22,6 V piek (§4b);
- de volledig overbrugde keten niet toestaan (§4).

## 4b. Besluiten en controles Vincent (14-12)
**Besluiten:**
- **Het deksel wordt een patchpaneel**, met gaten boven de drie torens.
- *(Vervallen als bindende maat, 15-12: 10 mm, besluit Vincent, HW-014 §7.)* **De tussenruimte is 20 mm**: een standaard M6-afstandsbus (`stack_study.board_gap`, was 21 mm). De stack wordt
  60,5 mm, dus 9,5 mm marge onder het deksel. De koelruimte boven de FET's verandert niet (38,8 mm; de controller
  ligt niet boven de FET's).
- **Gevolg voor HW-012:**
  - TSW-20 steekt 6,85 mm in de BCS-bus, de tip blijft 0,52 mm onder de bovenkant;
  - bij −0,5 mm stapeltolerantie komt de tip gelijk met de bovenkant (7,35 mm);
  - de tussenruimte moet dus uit de metalen toren komen (krappe lengtetolerantie, VERIFY), niet uit printdelen.

**Controle 1: stroomweg door de toren en de Kelvin-meting** (`test_config_modes.py`)
- **De toren is precies 20 mm** en draagt de controller niet.
  - De banaanbus gaat door een gat in de controller en zit met zijn schouder op het kopvlak van de toren.
  - De stroomweg is: bus → kopvlak → toren → voetvlak → vermogenspad (de huidige J101/J102-pad).
  - Er gaat geen stroom en geen insteekkracht door de controller.
  - De controller blijft op zijn eigen staanders.
- **Messing toren** (sleutelwijdte 10 en een boring van 6 mm gerekend, ρ 7·10⁻⁸ Ω·m, ASSUME): ≈ 24 µΩ, dus < 20 mW bij
  28 A.
  - De **contactvlakken** (bus–toren, toren–pad) en de bus zelf domineren. Die volgen uit de datasheet van het
    gekozen part (O-21) en de meting F-05.
- **Kelvin:** VS_A/VS_B/VS_DA blijven op de PCB-pad aan de voet van de toren.
  - Toren en bus zitten dus **buiten** de U-meting. Dat is de bedoeling van ADR-0009 #4: contactweerstand niet in de
    U-meting, wel apart diagnosticeerbaar.
  - Lees "vanaf de contactkraag" voortaan als "vanaf de voet van de toren".
- **L schuift naar (25; 73).** Op y 79 zou het gat voor de bus over de rand van de controller lopen.
- **Geometrie (gecorrigeerd na de audit):**
  - de toren is precies de tussenruimte;
  - de kraag van de bus zit dus op hoogte van de controllerprint;
  - **het gat in de controller moet de kraag vrijlaten** (kraag ~Ø 12, ASSUME, + speling), niet alleen de schacht;
  - daaromheen de koperloze ring (zie controle 4).

**Controle 2: blokkering**
- De steek blokkeert alleen een **brug** op de verkeerde plek (B–L).
- Losse patchkabels kunnen nog steeds verkeerd. Daarvoor blijven de centrale prechecks (§4).

**Controle 3: spanning en TVS** (gecorrigeerd na de audit van 14-12)
- **Mijn eerste claim, "BYPASS bij bronnen tot ~26 V", was fout. De correctie daarop ("≤ 25,4 A") was ook fout.**
- Met de schakelaar open in BYPASS loopt de ketenstroom door R. Maar R kan nooit meer spanning krijgen dan de bron
  levert. Dus geldt **U_schakelaar = min(U_bron, I × R)**, en dat is ≤ 16 V DC, of 22,6 V piek bij AC
  (`test_open_switch_in_bypass_stays_inside_the_module_rating`).
- **Bereik (audit 2):** dit is een **stationaire grens voor een spanningsbegrensde bron**, geen transiëntgrens.
  - Een inductieve, stroomgeregelde of terugleverende bron kan bij commutatie de klemmen tijdelijk boven de bron-EMK
    brengen. Kabelinductantie doet dat ook.
  - De transiëntgrens volgt uit D101, de strooi-inductantie en de FET-rating, en wordt gemeten (§6).
- Er is daarom geen aparte stroomgrens voor de spanning nodig. De stroomgrens in BYPASS is de **banaan- en
  brugrating, 28 A** (§4a).
- D101 blijft in rust (V_RWM 26 V > 22,6 V).
- Bij uitschakelen klemt D101 op V_C 42,1 V, gevalideerd tot 35,7 A. Dat ligt onder de 80 V van de IPT012N08N5.
  Voor de piek van 39,6 A is V_C niet gevalideerd; dat is dezelfde open regel als in LOAD (HDA-002).
- In BYPASS is de commutatielus kleiner dan in LOAD: de stroom gaat naar R in plaats van naar nul. De overshoot door
  de draadinductantie van R wordt bij de kwalificatie gemeten.
- **Thermisch gevolg (kwalificatie):**
  - in BYPASS leidt een fout (trip, UVLO, heartbeat-verlies) **niet tot uit, maar tot dissipatie in R**: stationair
    16²/0,57 = 449 W, bij een spanningsbegrensde bron (`steady_power_in_r`). Dat is niet de foutenergie van een
    inductieve of stroomgedwongen bron;
  - dat blijft zo tot de centrale afschakeling ingrijpt;
  - de duty-grens van 44,5 % (ADR-0009) bewaakt alleen de firmware;
  - **acceptatie als energie per weerstandspaar:** meet v_R(t) en i_R(t), bereken E = ∫ v_R·i_R dt tot de centrale
    afschakeling, vanaf de warmste begintemperatuur. Toegestaan is wat de weerstand doorstaat zonder blijvende drift
    buiten de kalibratie, zonder schade en zonder loskomen (§6).
  - 2 × 100 W nominaal zegt niets over hoelang 449 W mag. Daarvoor is een pulscurve van de fabrikant nodig, of de
    meting hierboven.

**Controle 4 (audit): de torens en de isolatiebarrière van de controller.**
- Op de controller ligt de SYS-kant op y < 37. De cel-kant ligt daarboven, gescheiden door een barrière van 4 mm
  (CA-IS374x).
- Met de voorgestelde posities:
  - **A (y 24,5) staat midden in de SYS-kant**;
  - **B (y 42,8) valt met zijn gat in de barrièrezone** (`test_a_and_b_need_a_cell_island_on_the_controller_sys_side`).
- Beide torens hebben celpotentiaal. Met deze positie van A is B niet volledig naar de cel-kant te schuiven: de
  brugsteek is vast, en A ligt 12,5 mm onder de barrière.
- Opties voor de herplaatsing (**orderstop: eerst kiezen, dan routeren**):
  - **(a)** een eiland op celpotentiaal in de SYS-kant: ≥ 4 mm koperloos rond A en B, op beide lagen, en de barrière
    loopt eromheen;
  - **(b)** PWR_A-koper op de vermogensprint doortrekken, zodat A en B allebei boven y ≈ 46 komen. Dat kost ruimte
    in het FET- en shuntgebied;
  - **(c)** de SYS-kant van de controller naar het andere einde draaien. Dan komt L in de SYS-kant.
- Mijn voorkeur is (a). Het is lokaal, en de barrièreregel is dezelfde als nu.

**Controle 5 (audit): blokkering tussen modules.**
- De steekcontrole kijkt alleen binnen één module.
- Op het patchpaneel liggen tien modules naast elkaar. Een brug tussen de aansluitingen van **twee buurmodules** moet
  ook onmogelijk zijn.
- Dat wordt getest zodra de opstelling op het koellichaam vastligt. Regel: geen aansluiting van een buurmodule op
  19,05 ± 0,5 mm.

## 4c. Kabellengtesimulator (gebruiker, 14-12)
- **Een BYPASS-module met de FET's aan ≈ 2,8 m** (koud, 1,9 mΩ) **tot 12 m** (RDS op de ontwerpgrens van 4 mΩ) aan
  25 mm²-kabel, heen en terug.
- **Met de FET's uit:** 0,6 Ω. Dat is een slechte verbinding of een kabelbreuk.
- **De module meet daarbij zelf** stroom en spanningsval. Een serieketen bootst zo een kabel na waarvan de lengte
  per module instelbaar is.
- **Grenzen:**
  - grof: één stap per module;
  - afhankelijk van de temperatuur (RDS(on));
  - ≤ 28 A per serieketen (banaan- en brugrating);
  - hogere stroom alleen met parallelle takken, en die halveren de weerstand weer;
  - PWM tussen aan en uit geeft een gemiddelde, maar geen echte kabel (rimpel).
- Bruikbaar dus voor spanningsvaltests met lage stroom, niet voor startstroom.

## 4d. Conceptmodel in de repo
`hardware/lc200/mech/concepts/lc200-rc2-stack-concept.scad` (OpenSCAD) bevat:
- het frame;
- de vermogensprint en de controller als platen, met de SYS-kant en de celkant gekleurd;
- de torens A, B en L met de kraag van de bus;
- de banaanbrug (`MODE="bypass"`, of `"load"` zonder brug);
- de pinkolommen van HW-012;
- het deksel als patchpaneel.

`test_mech_concepts.py` houdt de maten gelijk aan `stack_study`, `config_modes` en `bracket_rc2`. Het is een
concept, geen productiemodel.

![Conceptmodel, MODE bypass](img/hw013-concept-bypass.png)

## 5. Reactie op de onafhankelijke audit (audit 2, 14-12)
Overgenomen:
- **Bereik van de spanningsgrens**: zie controle 3 en de docstring van `open_switch_voltage`.
- **449 W** gelabeld als stationaire waarde. De acceptatie is een gemeten energie.
- **Foutpuls op bus en brug:**
  - de lokale trip ligt op ±51,4 A (RA-002) en dwingt de 28 A van de bus dus niet af;
  - in BYPASS met de FET aan kan de takstroom bij een configuratiefout tot de trip oplopen;
  - bus, brug en stapelstekker moeten daarom naast ≥ 30 A continu ook **de foutpuls tot de trip** doorstaan;
  - de vorm van die puls (amplitude, duur, herhaling) wordt nu een eis bij de partkeuze (O-21) en een test (§6).
- **Shunt na een BYPASS-trip:**
  - de shunt zit in de schakeltak;
  - na een trip ziet hij de ketenstroom niet meer;
  - de ketenstroom komt dan uit CH11 en uit (V_A − V_DA)/R;
  - de firmware mag de shunt in die toestand niet als ketenstroom lezen.
- **Kelvin aan de voet van de toren:**
  - dit is een ander meetpunt dan de contactkraag uit ADR-0009 #4;
  - de contactweerstand van toren, bus en stekker zit niet in de lokale meting;
  - diagnose gaat dan via vergelijking met CH11;
  - ADR-0009 #4 moet hiermee in lijn worden gebracht (na akkoord, samen met ADR-0007).
- **Precheck met gemeten waarden:**
  - één ingevoegde weerstand op −5 % geeft 16 V / 0,57 Ω = **28,07 A**, dus net boven 28,0 A
    (`test_one_inserted_resistor_is_not_exactly_28_a`);
  - de precheck rekent daarom met de gekalibreerde R en de gemeten bronspanning, niet met "er staat een weerstand in";
  - de precheck bouwt voort op de stroombegrensde topologietest van ADR-0004;
  - hij weigert te armen bij een all-bypass keten, een ontbrekende brug, een verkeerde patchkabel of een
    onverwachte serie-/parallelmatrix.
- **Optie (a), anders benoemd:** het is geen "eiland" met koper, maar een **3D-keepout voor geleiders** rond het
  metaal van toren en kraag.
  - Gaten NPTH of gefreesd, zonder koper.
  - De marge loopt vanaf het werkelijke buitenoppervlak van de gekozen bus.
  - Controle in 3D, niet alleen met een 2D-DRC-regel.
  - De 4 mm is de projectregel (CA-IS374x-creepage), geen normclaim.
  - **Wacht op bevestiging van Vincent.**

Mijn opmerking bij de audit: het testaantal klopt.
- Elk commit "Check results for X" legt de controle van commit X vast.
- Het resultaatbestand *in* `01b5b80` hoort bij `7d7c8d1` (409).
- Dat van `01b5b80` staat in `bf907ab` (410 passed).
- De zes skips zijn de tests van de RC2-vermogensprint: die wordt nog niet gegenereerd (bekend, RA-002).

## 6. Kwalificatiematrix LOAD/BYPASS (op de eerste twee sets)
| Test | Acceptatie |
|---|---|
| Bus + brug DC | Complete A–B-brug met stapelstekker, 28 A continu bij de warmste omgeving: stabiele contactweerstand en temperatuur, geen verkleuring of loskomen |
| Bus + brug foutpuls | Gemeten puls tot de trip (±51,4 A), herhaald tot degradatie zichtbaar zou worden: geen contactschade |
| AC-contact | 16 V RMS, ~28 A RMS / ~39,6 A piek over de bedrijfsduur |
| BYPASS uitschakelen | V_DS direct over FET en TVS, plus stroom en modulespanning, met de slechtste kabelinductantie: V_DS ruim onder 80 V, inclusief ringing |
| TVS-energie | Pulsstroom en -duur in D101 tegen de pulscurve van de fabrikant |
| Fout → weerstand | Trip met warme R: E = ∫vi dt tot de centrale afschakeling, geen blijvende R-drift buiten de kalibratie |
| CH11-plausibiliteit | LOAD, BYPASS-aan en BYPASS-getript: lokaal tegen CH11; de shunt wordt na de trip niet als ketenstroom gelezen |
| Topologie-precheck | Goede configuraties geaccepteerd; all-bypass, ontbrekende brug, verkeerde patchkabel, kortgesloten cel en onverwachte serie/parallel geweigerd vóór het armen |
| Buurmodulebrug | Over de complete opstelling van tien modules geen ongewenst paar binnen de brugenvelop |
| Torenmechaniek | Echte kraag en uitsparing, insteekkracht, aanhaalmoment M6, doorbuiging van de print, 20 mm-tolerantie en BCS/TSW-insteek met echte onderdelen |
| Isolatie en keepout | In 3D: ≥ projectmarge van geleidend metaal tot alle SYS-koper en -componenten, op alle lagen |
| Vermogenskoper | Vastgelegde stack-up en koperdikte; thermische meting van elke vernauwing bij 28 A; shunt-Kelvin niet geraakt |
| DfR | GATE, V_DS, OC_N, I_FAST en scopereferentie bereikbaar in de gemonteerde stack |
| Volledige stroomverbinding | Spanningsval pad–toren–bus–stekker–brug, inclusief de **stapelstekker**, bij 28 A en na insteekcycli; los van de Kelvin-meting aan de voet van de toren (ADR-0009 #4) |
| Regressie | Vermogensprint gegenereerd en zonder skips door dezelfde controles; geen onverwachte xfails |

## 7. Advies
- **J107 (RES_LO, derde banaanaansluiting) meenemen in de herplaatsing van de vermogensprint.** Achteraf niet te maken.
- De **brug** als losse configuratiehardware.
- Geen dubbele A-einde-pads en geen PWR_B-koper naar het A-einde.
- In het schema verandert alleen één onderdeel (J107 op RES_LO).

**Orderstops vóór de PCB-bestelling (audit 2, overgenomen):**
- gekozen en gemeten banaanbus en brug, met continue rating én foutpulsrating;
- de keepout rond A/B op de controller met de echte geometrie;
- de controle op een brug tussen buurmodules;
- echte footprints voor BCS, TSW en SATA;
- routing van de vermogensprint met koperberekening;
- de tests van de vermogensprint zonder skips;
- ADR-0007 bijgewerkt.

**Open voor Vincent (na de audit):**
1. Torens in de SYS-kant van de controller: optie (a), (b) of (c) (controle 4). Beide audits adviseren (a).
2. **ADR-0007 §2** zegt "banaanbussen (2 × 4 mm) bovenop worden gedragen door het frame". Dit ontwerp heeft er drie,
   gedragen door messing torens op de vermogensprint (in lijn met ADR-0009 #3). De ADR moet worden bijgewerkt; dat
   doe ik pas na akkoord.
3. Een brug met een geverifieerde rating ≥ 30 A (TS-LC-04), plus de maten van de brug die Vincent heeft.
4. **Strijdigheid in ADR-0007:** die zegt "geen productieorder vóór de kwalificatie van twee prototypes", terwijl het
   plan is 15 sets te bestellen en de eerste twee te kwalificeren. Kies één van de twee:
   - "2 prototypes vóór de productieorder";
   - "15 identieke sets, de eerste 2 kwalificeren, de overige 13 pas vrijgeven na de kwalificatie".

Daarna verwerk ik dit in de herplaatsing.

## 8. Besluiten Vincent (14-12-2026)
| # | Besluit |
|---|---|
| 1 | **Optie (a)**: een 3D-keepout voor geleiders rond toren en kraag A/B op de controller, vanaf het werkelijke metaal, **inclusief montagetoleranties**. |
| 2 | **De controller wordt nu herplaatst**, met een ruime parametrische envelop. De definitieve uitsparingen en footprints volgen pas na de selectie van bus en brug. |
| 3 | **ADR-0007 en ADR-0009 zijn bijgewerkt:** drie torens; Kelvin-meting aan de voet van de toren; de contactweerstand wordt apart gekwalificeerd. |
| 4 | **15 printsets, vrijgave in drie stappen** (ADR-0007 §10): fabricage (15), kwalificatie (2), serie (13, pas na een geslaagde kwalificatie). Het risico dat alle vijftien een modificatie nodig hebben is bewust geaccepteerd. |

Technische punten bij de besluiten:
- **De 28 A-grens:**
  - de precheck rekent met de hoogste bronspanning tijdens bedrijf plus de meetonzekerheid;
  - en met de laagste R die de kalibratieonzekerheid en de TCR toelaten (`precheck_current_bound`);
  - de invoer komt uit de kalibratie en de datasheets (VERIFY).
- **Volledige stroomverbinding:** gemeten tijdens de kwalificatie, met de stapelstekker apart (§6).

**Vrijgavestatus:**

| Stap | Status |
|---|---|
| Controller herplaatsen | GO |
| Vermogensprint verder ontwikkelen | GO |
| ADR's bijwerken | gedaan |
| Definitieve mechanische vrijgave | wacht op de selectie van bus en brug |
| PCB-bestelling | NO-GO |

## 9. Herplaatsing van beide printen (Claude, 14-12, besluit 2)
Beide printen zijn opnieuw geplaatst, nog **niet gerouteerd**. DRC: 0 overtredingen, 0 footprintfouten. Ontbrekende
verbindingen zijn tot de routing een WARN in `check_all` (markeerbestand `PLACEMENT_ONLY` per print). De eerder
gerouteerde controller is daarmee vervangen; de routing volgt na deze mechanische controle.

**Posities** (printcoördinaten, `config_modes.TERMINALS`; getest in `test_config_modes.py` en de PCB-tests):

| Toren | x, y (mm) | Net | Kant op de controller |
|---|---|---|---|
| A | 43,0 ; 30,0 | PWR_A | SYS-kant: 3D-keepout r 10,5 (optie (a)) |
| B | 43,0 ; 49,05 | PWR_B | celkant, naast de pocket van Q102 |
| L | 25,0 ; 76,5 | RES_LO | celkant, in een randuitsparing van de controller |

**Wat de plaatsing opleverde** (dit waren echte conflicten, gevonden doordat de geometrie werd uitgerekend):
- **L had op de oude vermogensprint geen plek.** L staat nu tussen de draadpads aan het B-einde. Die pads zijn
  daarvoor 1,75 mm naar buiten gezet (de draden worden iets verder gebogen; `bracket_rc2.WIRE_PAD_B_SHIFT`).
- **De kop van de bout onder L valt op het platform van het frame.** Het frame krijgt daarvoor een kom: r 5,75,
  4 mm diep, met 2 mm vloer boven de hals. De kom staat open naar het einde van het platform. Boutkop ISO 7380 M6 is
  ASSUME. De frame-STL is opnieuw gegenereerd. Verder is het frame niet veranderd.
- **De barrièreband van de controller blokkeerde B.** Met PS401 en U301 op hun oude plek paste geen paar A/B op
  19,05 mm. Ze zijn verschoven (PS401 x 13,35, U301 paar-x 23,75). Daarna liggen A en B langs de rechterrand, met de
  brug in de lengterichting. **Alleen A ligt in de SYS-kant.**
- **Print-op-print:** J701A/B en J702A/B staan nu op (2,4 ; 42) en (8,6 ; 44,5) (`config_modes.B2B`), op beide
  printen gelijk. De controller gebruikt voorlopig hetzelfde gatenpatroon als de pinheader (zie HW-012 §6).
- De torens A/B hebben een eigen footprint `Tower_M6_Pad11`: pad Ø 11, gat 6,4, courtyard r 5,9.

## 10. STL-set 1:1 (voor de definitieve routing)
`python3 hardware/lc200/kicad/tools/stl_rc2.py` maakt `hardware/lc200/mech/lc200-rc2-stl/`. Alles wordt afgeleid
uit de ontwerpbestanden: de printen met componenten uit de `.kicad_pcb` (kicad-cli), het frame uit `bracket_rc2.py`,
de hoogtes uit `stack_study.py`, de torenposities uit `config_modes.py`. Er is niets met de hand nagetekend.

| Bestand | Inhoud | Status |
|---|---|---|
| `lc200-rc2_power.stl` | vermogensprint + KiCad-modellen (FET's, shunt, connectoren, gaten) op z 27,3 | uit de plaatsing |
| `lc200-rc2_controller.stl` | controller + modellen, uitsparingen A/B en randuitsparing L, op z 48,9 | uit de plaatsing |
| `lc200-rc2_frame.stl` | weerstandsklemmen (goedgekeurde geometrie) + kom onder L | goedgekeurd + kom |
| `lc200-rc2_resistors_REFERENCE.stl` | weerstandspaar uit de gemeten maten; draadverloop ASSUME | referentie |
| `lc200-rc2_provisional_VOORLOPIG.stl` | torens (zeskant 10 SW, 20 mm), boutkoppen, buskragen Ø 12, brug op A–B, TSW-pinnen, BCS-lichamen, blokken voor PS401/RS101/SATA | **VOORLOPIG** |
| `lc200-rc2_lid_VOORLOPIG.stl` | deksel als patchpaneel op 70 mm, gaten boven de torens | **VOORLOPIG** |
| `lc200-rc2_assembly.stl` | alles hierboven in één bestand, zonder deksel | |
| `lc200-rc2_placement-jig.stl` (+ `_left`/`_right`) | mal 300 × 170 × 2 voor tien modules, in twee helften voor een bed van 256 mm | koellichaam VERIFY |
| `lc200-rc2_10x-envelope.stl` | tien modulevolumes van 70 mm hoog op het koellichaam, om de scan op te passen | koellichaam VERIFY |

Eén assenstelsel voor alles: x = print-x, y = 82,5 − print-y (KiCad-oorsprong), z = omhoog vanaf het
koellichaamvlak. Wat VOORLOPIG is, staat zo in de bestandsnaam. Die maten zijn ASSUME en worden vervangen zodra
bus, brug en Samtec-delen gekozen zijn.

**Opstelling van tien modules** (`panel_rc2.py`, PROPOSED): "3 / 2×2 / 3" op 300 × 170 (VERIFY).
- Buitenste kolommen: drie modules dwars, het B-einde (toren L, draden) naar de rand van het koellichaam.
- Midden: een blok van 2 × 2 in de lengte, de A-einden tegen elkaar.
- Ruimte tussen modules in x: 7,0 mm. **In het middenblok in y maar 1,7 mm** (2 × 82,5 = 165 van 170). Een busbar
  langs de korte kant van het middenblok past daar dus niet; die moet over de modules heen of langs x.
- **Controle 5 (§4b) is nu getest:** er is geen paar aansluitingen van twee verschillende modules op 19,05 ± 0,5 mm.
  De kortste afstand tussen aansluitingen van verschillende modules is 45,8 mm (`test_stl_rc2.py`).

**Wat de STL's laten zien:**
- De stack blijft onder het deksel. Alleen de stapelstift van de brug (~22 mm, ASSUME) steekt erdoor, zoals bedoeld
  bij het patchpaneel (§4b).
- **Te controleren met de geprinte delen en de scan:**
  - schroef- en busbereik;
  - busbarruimte;
  - de volgorde van in- en uitbouw;
  - de luchtstroom over de FET's;
  - ruimte voor extra koeling: 38,8 mm boven de FET's, met de controller als grens. *(Onjuist, 15-12: de controller ligt boven de FET's. Zie HW-014 §2 en §4.)*

## 11. Proefpassing: printbare modellen en revisie (Vincent 14-12: GO controller, STL-proefmodellen)
Opdracht 14-12: een complete STL-set 1:1 vanuit de actuele PCB- en CAD-bestanden, voor een fysieke proefpassing. De
definitieve mechanische vrijgave volgt pas daarna. Geen architectuurwijziging, geen bestelling.

**Wat er bij §10 is bijgekomen:**
- **Afstandhouders** M3 × 20 tussen de printen op H1–H4 (8/42 ; 10,25/72,25). De posities komen uit de `.kicad_pcb`
  en zijn op beide printen gelijk (getest). Ze zitten in de assemblage (`lc200-rc2_standoffs_ASSUME.stl`).
- **Printbare losse delen** in `lc200-rc2-stl/print/`, met printadvies en een checklist in `print/README.md`:
  - printplaten met de exacte omtrek en gaten uit KiCad (`--board-only`), 1,6 mm dik;
  - componentenveloppen: courtyard × de hoogste modelpunt uit het KiCad-model, alleen voor onderdelen ≥ 1,5 mm;
  - torens 20 mm, afstandhouders 20 mm, buskragen, brug en stapelstift, Samtec-lichamen, deksel.
- **Snel en zuinig printen zonder maatverlies:**
  - enveloppen in plaats van de gedetailleerde SMD-modellen;
  - kleine onderdelen weggelaten;
  - alles plat en zonder support;
  - lage infill (§ print/README).

  Buitenmaten, dikte, lengtes en gatposities blijven nominaal. Gaten naboren in plaats van het model te corrigeren.
- **Voorlopig gemarkeerd** (naam `_VOORLOPIG`, op de brug ook ingegraveerd): torens, banaanbussen en brug,
  stapelstekkers (TSW/BCS), deksel. De maten zijn ASSUME of VERIFY en worden vervangen na de selectie (O-21, HW-012).
- **Revisiegegevens** in `lc200-rc2-stl/MANIFEST.json`:
  - de broncommit en of er niet-gecommitte bronnen waren;
  - versies van kicad-cli en OpenSCAD;
  - sha256 van elk bronbestand en elk uitvoerbestand;
  - per STL het aantal driehoeken en de buitenmaten.

  `test_stl_rc2.py` faalt zodra een bron verandert zonder dat de STL's opnieuw gemaakt zijn. De set kan dus niet
  ongemerkt verouderen.

**Fysiek te controleren** (de uitkomst graag terug in deze sectie):

| Controle | Waarmee |
|---|---|
| Montagevolgorde en bereikbaarheid (schroeven, banaan, brug) | proefmodel van één module, volgorde in print/README |
| Afstand tussen de tien modules | mal (twee helften) op het koellichaam; 7,0 mm in x, 1,7 mm in het middenblok (§10) |
| Ruimte voor busbars en bedrading | mal + `lc200-rc2_10x-envelope.stl` in de scan |
| LOAD/BYPASS | brug op A–B; L blijft vrij; geen brug naar een buurmodule mogelijk (getest, §10) |
| Ruimte voor extra koeling van de FET's | *15-12:* reservering voor koelribben onder Q101/Q102, 9,3 mm hoog (HW-014 §4); boven de FET's 7,7 mm tot de controller |
| Luchtstroom en bouwhoogte | gemeten 62,93 mm (MEASURED, 15-12; verklaring en nieuwe stack van 52,5 mm in HW-014 §1–2); luchtkanaal onder de vermogensprint (HW-014 §5) |
| Eén module vervangen | brug, controller en vermogensprint los zonder de buren aan te raken |

**Voorlopige routing** mag parallel lopen (Vincent 14-12). Die verandert de omtrek, gaten en onderdeelposities niet.
Wel verandert de `.kicad_pcb`, en dan vraagt de revisietest om de STL's opnieuw te maken.

**Stand van de voorlopige routing (14-12):**
- **Controller: gerouteerd, DRC 0 overtredingen / 0 open / 0 footprintfouten, inclusief schemapariteit.**
  - De barrièretest TS-ISO-02 draait weer mee. De uitzonderingsstrook voor PS401 wordt nu uit de padposities in de
    print gelezen (pinkolom x 17,35), niet uit een vaste constante.
  - De kraaggaten A/B zijn nu cirkels op Edge.Cuts, net als de randuitsparing bij L. Een naamloze NPTH-footprint
    brak de SES-import van freerouting.
  - Freerouting is niet deterministisch. Van zes pogingen was de vierde schoon (eerder 10/12, 1/9, 0/2
    overtredingen/open), en die is vastgelegd. Een nieuwe run van `layout_rc2_ctrl.py` geeft dus een andere routing.
- **Vermogensprint: nog alleen geplaatst** (`PLACEMENT_ONLY`).
  - Eén freerouting-run gaf 30 open verbindingen en 69 overtredingen, waarvan 40 ringbreedte van vias
    (0,075 < 0,1 mm) en de rest gatafstanden.
  - Dit vraagt gericht werk aan de viadefinitie en de drukke FET-/shuntzone. Het volgt na de proefpassing.
- **Vermogensprint, stand 16-12 (routing vrijgegeven door Vincent 15-12, HW-014 §7):** in de generator
  (`layout_rc2_power.py`) zijn opgelost:
  - **ringbreedte:** freerouting zet vias van 0,45/0,3 (ring 0,075). `fix_router_vias` maakt na de SES-import het gat
    0,2 (ring 0,125). Daarmee verdwijnen ook de gatafstandsfouten (0,227–0,236 < 0,25);
  - **ISO_AGND-vlak:** In1 is nu een power-laag (`LT_POWER`). Freerouting legde er 375 sporen in en brak het vlak in 29
    eilanden;
  - **randafstand:** een keepout van 0,55 mm langs de rand. Freerouting negeerde de 0,3 mm koper–rand;
  - **ISO_DGND laat gegoten met volle padverbinding:** geen starved thermals;
  - **TP's uit de koelribzone en CA-33-vensters** (HW-014 §4).
- **Uitkomst van de routing:** 88 → ~25 overtredingen en 39 → ~23 open verbindingen. Freerouting is op dezelfde invoer
  deterministisch; herhalen helpt dus niet.
- **De open verbindingen zitten in de vermogenstrap:** ISO_GND-aftakkingen (DZ101, NT401, R103), PWR_A NT101 → J101,
  PWR_B NT102/C103, Kelvin SHUNT_KP/KN en 12V_ISO. Dat vraagt gerichte voorroutering en plaatsing van die aftakkingen.
  Een autorouterrun lost het niet op.
- De print blijft vastgelegd als **geplaatst** (`PLACEMENT_ONLY`, DRC 0 overtredingen), tot er een DRC-schone routing is.
