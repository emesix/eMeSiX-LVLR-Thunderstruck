# HW-013 — LC200: LOAD/BYPASS met één print (brainstorm, 14-12-2026)

Status: **J107 en de modecontrole zijn ingevoerd (14-12)**. De plaatsing volgt bij de herplaatsing van de vermogensprint. Er zijn nog besluiten van Vincent nodig. Aanleiding: overleg tussen Vincent en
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

![Proefpassing: brug op J101/J102, J107 met uitgaande draad aan het B-einde](img/hw013-bypass-fit.png)

*Proefpassing:*
- frame en vermogensprint (werkkopie, nog met de oude J701-header);
- de brug met moeren hoog: 14 mm boven de print, in een tussenruimte van 21 mm;
- de brug gaat erop vóór de controller (dezelfde montagevolgorde als RA-002 M6).

## 3. Antwoorden op de vragen uit de brainstorm
| Vraag | Antwoord |
|---|---|
| Interleaved posities elektrisch correct? | Ja, maar posities 3 en 4 zijn hetzelfde net. Alleen het A-einde kiest. |
| Met bestaande cartridge en beugel? | Verschuiven kan niet (staanders op de inserts). Draad ombuigen kan, maar vraagt PWR_B-koper aan het A-einde. **De brug-variant raakt cartridge en beugel niet.** |
| RES_LO extern toegankelijk? | J107, een extra draadpad op de RES_LO-strip aan het B-einde. Kort pad naar de drain van Q101 via de RES_LO-pocket. |
| Zelfde print voor beide modi? | Ja. Alleen de brug en de aansluiting verschillen. |
| Vermogenskoper | LOAD: ongewijzigd. BYPASS: dezelfde vlakken. De ketenstroom loopt J102 → FET's → RES_LO-pocket → J107, en de RES_LO-strip moet de volle stroom naar J107 voeren (meenemen in de koperberekening van RA-002 M4). |
| Shunt | LOAD: modulestroom. BYPASS: alleen de FET-tak. |
| Spanningsmeting | V_A, V_DA en V_B gaan al naar de ADC. In BYPASS is V_A = V_B, en V_A − V_DA is de spanning over R. Die geeft de weerstandsstroom (R gekalibreerd, met TCR). |
| Topologie herkennen | Met de bestaande metingen, in een stroombegrensde precheck. Met de FET uit is in LOAD de stroom 0 en V_A − V_B gelijk aan de bron. In BYPASS loopt de stroom door R, is V_A = V_B en V_DA ≠ V_A. Geen extra hardware. |
| Thermisch | In BYPASS geleiden de FET's het grootste deel van de tijd. De FET-temperatuur (kwalificatie, RA-002 M5) weegt zwaarder. R dissipeert alleen als hij is ingevoegd. |
| Spanning over de open schakelaar | BYPASS: I × R. Zie §4b (gecorrigeerd 14-12). |
| Nog eenvoudiger? | Ja: de brug (§2). |
| Meerkosten per module | Print: geen extra oppervlak, alleen een pad (J107) en het koper. Hardware: één brug of kabel met twee ogen. Schatting minder dan € 1 per module; geen offerte. |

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
  - L op de RES_LO-strip (25; 79).

**De stack:** de aansluitingen moeten bereikbaar zijn als de controller erop zit.
- **Concept:** een **messing M6-zeskantafstandsbus** per aansluiting, van de vermogensprint tot het niveau van de
  controller, met de 4 mm-bus bovenop.
- De torens gaan door een vrijloopgat in de controller met een koperloze ring. Bij < 100 V (ADR-0002) is dat
  functionele isolatie.
- Zo zijn de vermogensaansluitingen **tegelijk de dragende staanders**. De insteekkracht gaat via de toren naar de
  vermogensprint en de beugel, niet via soldeer. Dat lost ook RA-002 M6 op (bouten onbereikbaar onder de
  controller).
- De stroom loopt door de toren, niet door controllerkoper.
- Gevolg voor de tussenruimte: kies de staanderlengte uit de standaardreeks (20 of 25 mm, VERIFY). Daarop worden ook
  de pinnen van HW-012 opnieuw gerekend: bij 20 mm geeft TSW-20 6,85 mm insteek, bij 25 mm is TSW-21 nodig.

![Concept: drie banaantorens door de controller, brug op A–B](img/hw013-banana_iso.png)
![Zijaanzicht met deksel op 70 mm](img/hw013-banana_side.png)

**De proefpassing laat één knelpunt zien: de hoogte.**
- De balk van de brug zit op ~61 mm, dat past.
- **De stapelstift (~22 mm, geschat uit de foto) steekt door het deksel op 70 mm.** Ook een aanvoerkabel van boven
  past niet onder het deksel.
- Oplossingen:
  - **gaten in het deksel boven de torens.** Het deksel wordt dan een **patchpaneel**, en dat past bij het
    patchkabelconcept voor nPmS (ADR-0010);
  - of een brug zonder stapelstift.
- **Maten die Vincent aan zijn brug kan meten:** de pinafstand, de hoogte van balk en stift, en de diameter van de
  pinnen.

**Grenzen (hoofdcontroller):**
- in BYPASS draagt de module de volle ketenstroom, dus **ketenstroom ≤ 28 A DC** (ADR-0007, banaanrating);
- de ketenstroom in BYPASS ≤ 25,4 A (§4b; de eerdere "bronnen tot ~26 V" was fout);
- de volledig overbrugde keten niet toestaan (§4).

## 4b. Besluiten en controles Vincent (14-12)
**Besluiten:**
- **Het deksel wordt een patchpaneel**, met gaten boven de drie torens.
- **De tussenruimte is 20 mm**: een standaard M6-afstandsbus (`stack_study.board_gap`, was 21 mm). De stack wordt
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
- De controller krijgt drie gaten (Ø van de busschacht + speling, met een koperloze ring). Dat gaat mee in de
  herplaatsing van de controller.

**Controle 2: blokkering**
- De steek blokkeert alleen een **brug** op de verkeerde plek (B–L).
- Losse patchkabels kunnen nog steeds verkeerd. Daarvoor blijven de centrale prechecks (§4).

**Controle 3: spanning en TVS. Mijn eerdere "BYPASS bij bronnen tot ~26 V" was fout.**
- Met de schakelaar open in BYPASS ziet de schakelaar **I × R, niet de bron**: bij 28 A en R +5 % is dat **17,6 V**.
  Dat is boven de modulerating van 16 V (`Bank.v_dc_max`), waarop ook de U-meting is ontworpen.
- **Regel voor de hoofdcontroller: ketenstroom in BYPASS ≤ 16 V / 0,63 Ω = 25,4 A.**
- Daaronder blijft D101 in rust (V_RWM 26 V).
- Bij uitschakelen klemt D101 op V_C 42,1 V, gevalideerd tot 35,7 A. Dat ligt onder de 80 V van de IPT012N08N5.
  Voor de piek van 39,6 A is V_C niet gevalideerd: dat is dezelfde open regel als in LOAD (HDA-002).
- De systeemspanning blijft 16 V DC.
- In BYPASS is de commutatielus kleiner dan in LOAD: de stroom gaat naar R in plaats van naar nul. De
  overshoot door de draadinductantie van R wordt bij de kwalificatie gemeten.

## 4c. Kabellengtesimulator (gebruiker, 14-12)
- **Een BYPASS-module met de FET's aan ≈ 2,8 m** (koud, 1,9 mΩ) **tot 12 m** (RDS op de ontwerpgrens van 4 mΩ) aan
  25 mm²-kabel, heen en terug.
- **Met de FET's uit:** 0,6 Ω. Dat is een slechte verbinding of een kabelbreuk.
- **De module meet daarbij zelf** stroom en spanningsval. Een serieketen bootst zo een kabel na waarvan de lengte
  per module instelbaar is.
- **Grenzen:**
  - grof: één stap per module;
  - afhankelijk van de temperatuur (RDS(on));
  - ≤ 25,4 A per serieketen;
  - hogere stroom alleen met parallelle takken, en die halveren de weerstand weer;
  - PWM tussen aan en uit geeft een gemiddelde, maar geen echte kabel (rimpel).
- Bruikbaar dus voor spanningsvaltests met lage stroom, niet voor startstroom.

## 5. Advies
- **J107 (RES_LO-draadpad) meenemen in de herplaatsing van de vermogensprint.** Kosten ~nul, achteraf niet te maken.
- De **brug** als losse configuratiehardware.
- Geen dubbele A-einde-pads en geen PWR_B-koper naar het A-einde.
- In het schema verandert alleen één onderdeel (J107 op RES_LO).

Besluit Vincent nodig. Daarna verwerk ik dit in de herplaatsing.
