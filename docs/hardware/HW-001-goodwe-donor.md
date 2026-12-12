# HW-001 — Hardware-baseline na demontage van de GoodWe-donor (10-12-2026)

Bron: hardware-handover van de gebruiker (10-12-2026), getoetst aan de repository op HEAD `c8ba8df` + HDA-001.
Geen redesign: de LC200-architectuur (ADR-0007), het zwevend bewaakte CHASSIS (O-24) en de schakelmatrix blijven.

Classificatie per waarde: **F** = fysiek vastgesteld, **B** = berekend (met test), **A** = aangenomen,
**V** = nog te verifiëren.

## 1. Inventaris

| Onderdeel | Status | Rol in Thunderstruck |
|---|---|---|
| Aluminium inverterbehuizing | F, beschikbaar | kast; wordt aangepast aan de vermogensmodule (TS-MECH-01) |
| Koellichaam, gedemonteerd | F, beschikbaar | dock voor 10 × LC200 (§2) |
| Originele bevestigingsmiddelen | F | hergebruik waar praktisch (TS-MECH-04) |
| DC-lastscheider GHX5-32P | F (typeplaat), niet gekwalificeerd | **niet als hoofdscheider** bij 10P1S-stroom (§6) |
| Ringkernspoelen (o.a. 141-10030-03) | F, niet gekarakteriseerd | geen afhankelijkheid; bewaren |
| HF-LPB100 WiFi-UART + antenne | F, configuratie onbekend | optioneel UART↔TCP voor de controller; geen reverse-engineeringproject |
| Defecte inverterprint | F | onderdelendonor |
| 2 × Finder-relais, behuizing gesmolten | F | afgeschreven; faalbeeld relevant voor TS-LC-08 (§7) |
| 20 × 1,2 Ω / 100 W | besteld, V | maten, fabrikant en datasheet (O-26) |
| Geforceerde koeling | nog te ontwerpen | TS-THERM-05 |

## 2. Koellichaam

| Grootheid | Waarde | Klasse |
|---|---|---|
| Massa | **2,2 kg** | F (gewogen) — de repo ging uit van 3,0 kg (A) |
| Lengte × breedte | ~300 × 170 mm | V (voorlopige maat) |
| Bruto vlak | 51 000 mm² | B |
| Soortelijke warmte | 900 J/(kg·K) | A (legering onbekend) |
| Thermische capaciteit | **1 980 J/K** | B (`test_heatsink_capacity_from_measured_mass`) |
| Montagevlak | vlakgefreesd, afdichtingsgroef, originele bevestigingspunten | F (visueel) |
| Dikte basisplaat, bruikbaar vlak vlak, R_th naar omgeving | — | V (O-27, O-34) |

**Besluiten van de gebruiker:** het koellichaam is leidend, de behuizing wordt aangepast (binnenframe uitzagen
na de definitieve layout); geen extra heatspreader; geen IP-eis; voorlopig niet zagen of boren (TS-MECH-01…05).

## 3. Layout van 20 weerstanden / 10 LC200-cartridges (`layout.py`, `test_layout.py`)

> **Bijgewerkt 12-12-2026:** tien paren passen fysiek in een gemengde indeling (3 dwars, 2 × 2 langs, 3 dwars;
> HW-002 §1). Het rekenmodel hieronder blijft als achtergrond; de lip-nesting is niet meer de enige route.

Smalle weerstand (V, generieke referentiematen): behuizing 60 × 21 × 16 mm, 82 mm met lippen. Rechthoekige
envelop = totale lengte × breedte. Een **LC200 is een paar weerstanden naast elkaar met de PCB erboven**
(ADR-0007 §1), envelop (2 × 21 + spleet) × 82 mm. Spleet 3 mm, tenzij anders vermeld.

| Layout | Randzone | Weerstanden | LC200-cartridges |
|---|---|---|---|
| orthogonaal, lengte langs 300 mm (handover) | 0 | **21** | **9** (7 rijen per kolom: per kolom één wees) |
| idem | 3 mm | 18 | 9 |
| idem, spleet 2 mm | 5 mm | 21 | — |
| orthogonaal, gedraaid (lengte dwars) | 1,5 mm | — | 12 |
| idem | 3 mm | — | 6 |
| gemengd (langs + gedraaide strook) | 3 mm | — | 9 |
| **lip-nesting dwars**: 2 rijen, halve pitch verspringing, lippen om en om in één gedeelde strook | 5–8,5 mm | 22 | **10** |

**Conclusies (B, rechthoekmodel, geen CAD):**
- De "21 posities" van de handover kloppen voor losse weerstanden zonder randzone. Maar **21 posities zijn geen 10
  cartridges**: met de LC200-paren levert dat raster er 9 op. Ook een gedraaid raster haalt er 10 alleen met een randzone ≤ 1,5 mm.
- **Lip-nesting is het enige onderzochte patroon dat 10 cartridges haalt met een echte randzone** (tot 8,5 mm). Voorwaarden
  (V): bruikbare breedte ≥ 153 mm (2 × 60 + 3 × 11), en de lip moet smaller zijn dan een halve pitch (~12 mm) en
  gecentreerd zitten. Alle lippen komen dan in één middenstrook: goed bereikbaar voor de bedrading en kort naar de PCB's.
- Diagonale plaatsing levert bij lange smalle delen in een rechthoek geen extra posities op. Het nut zit in de
  bereikbaarheid van de lippen, niet in het aantal. Niet verder uitgewerkt.
- 20 behuizingen bedekken 49 % van het bruto vlak.
- **Gevolg voor de FET-koeling (O-35):** met de PCB boven het paar bestaat het pad "FET-tab → thermal pad →
  koellichaam" uit ADR-0002 niet vanzelf. Opties: koeling via PCB-koper (bij het gekozen part ≈ 2 mΩ is dat 1,4 W
  per FET bij 26,7 A; de grens `p_fet_cont_max` = 3 W is ASSUME), een klein beugeltje naar het koellichaam, of een
  apart profiel. Bij een metalen beugel of profiel geldt TS-SAFE-12 (verbinden met CHASSIS).

## 4. Belastingsprofielen

**Handovertabel (10P1S = 20 × 1,2 Ω parallel = 0,060 Ω, alleen weerstanden): klopt** (`test_handover_10p1s_load_table`).
9 V → 150 A / 67,5 W per weerstand … 14,4 V → 240 A / 172,8 W (1,73 × typeplaat) … 16 V → 266,7 A / 213,3 W.
Met de schakelweerstand (2 × 4 mΩ hot ontwerpmaximum + shunt per cel): **263 A bij 16 V** (B). Per module ≤ 26,7 A:
banaanbussen ongewijzigd (TS-LC-04). De schakelmatrix blijft zoals hij is: "20 parallel" is 10P1S.

## 5. HiCap-puls en thermiek

| Grootheid | Ideaal RC (handover) | Met repo-waarden (ESR 2 mΩ A, kabel 2 mΩ A, RDS(on) hot) |
|---|---|---|
| I₀ bij 14,4 V | 240 A | 222 A |
| τ | 12,0 s | 12,97 s |
| tijd tot 9 V aan de klemmen | 5,64 s | 5,69 s |
| afgegeven energie 14,4 → 9 V | 12 636 J | 12 112 J |
| per weerstand | **632 J** | 560 J |
| gemiddeld per weerstand over de puls | 112 W (1,12 × typeplaat) | — |

Het ideale model is dus conservatief voor de weerstanden. 14,4 V is de bedrijfsreferentie en 16 V de worstcase
in de repo (25,6 kJ); de ondergrens van 9 V is een referentiescenario (A).

**Koellichaam, adiabatisch (B, `test_adiabatic_heatsink_rise`):** 2/6/10 kJ → 1,0/3,0/5,1 K; HiCap 14,4 → 9 V
6,4 K; volledig 14,4 → 0 V 10,5 K; 16 V volledig 12,9 K. Het AUDIT-001-voorbeeld (17,3 kJ) wordt **8,7 K** in plaats van 6,4 K.

**Maar het hele koellichaam doet niet mee in één puls:** de warmte dringt in 5,6 s maar ~15–21 mm door
(√(α·t), α 4…8·10⁻⁵ m²/s, A). De basisplaat onder de weerstanden warmt dus sterker op dan het gemiddelde; de vinnen
volgen later. Hoeveel sterker hangt af van de dikte van de basisplaat (O-27). De beperkende factoren blijven
zoals de handover zegt: de thermische impedantie wikkeling → behuizing, de pulsbelastbaarheid en de overgang naar
het koellichaam. Dat vraagt de datasheet (O-26) en een meting (TS-THERM-05). **Hiermee is niet aangetoond dat de
weerstanden binnen hun specificatie blijven.**

**Herhaling:** minimale pulsinterval = E_puls / P_koel (`min_pulse_interval`). P_koel is onbekend tot TS-THERM-05;
ter illustratie: bij 300 W koelvermogen geeft 12,6 kJ 42 s.

**Vastgelopen FET (HDA-04), per weerstand:** volledige HiCap bij 14,4 V (20,7 kJ) in één paar is ≈ 16 × de 632 J
van een normale puls; verdeeld over alle 20 weerstanden is het 1,04 kJ elk. De conclusie van HDA-04 verandert niet.

## 6. Lastscheider GHX5-32P

Typeplaat (F): I_e 25 A, 1000 VDC, I_th 32 A, DC-21B, IEC 60947-3. Onderscheid: stroom voeren gesloten, inschakelen,
onderbreken, continu.
- In 10P1S loopt tot 263 A: **8 × I_th**. Een kortstondige stroomvastheid (I_cw) is niet opgegeven. Als hoofdscheider
  in het DUT-pad (TS-SAFE-06) is hij daarmee **niet bruikbaar**, ook niet als hij alleen stroomloos wordt bediend.
  Karakteriseren (4-draads R, spanningsval bij pulsen) kan een ontbrekende fabrikantrating niet vervangen.
- Wel kandidaat waar de stroom ≤ I_e blijft: AUX-ingang, het pad van de labvoeding of de topologietest, configuraties
  2P5S/1P10S. De 1000 VDC-rating geldt voor de poolschakeling op het schema van de fabrikant en is bij 16 V niet relevant.
- De ervaring van de gebruiker (destructieve proef bij 1200 VDC / 120 A: contactbrug gesmolten en uitgeworpen)
  bevestigt het verschil tussen gesloten-contactbelasting en DC-vlamboogbelasting.
- **Open vraag voor de gebruiker (O-25):** na HDA-04 is de scheider geen veiligheidsfunctie meer, maar een middel voor
  scheiding en herstel. Moet hij dan onder last kunnen schakelen (TS-SAFE-06 zegt "lastscheider"), of volstaat een
  stroomloos bediende scheiding die de stroom wel gesloten kan voeren? Dat bepaalt de BOM-post.

## 7. Overige observaties
- **Gesmolten Finder-relais:** contactdegradatie die lokaal warmte opbouwt. Dat is precies het risico voor
  banaanbussen, patchkabels en busbar-klemmen (TS-LC-04/08). Softwarematig zonder extra hardware (voorstel, niet
  geïmplementeerd): de bestaande KVL-controle "netwerkklem tegenover CH11 na de kabelval" (TS-MEAS-05) als trend van
  de contactweerstand per verbinding.
- **WiFi-module:** alleen hergebruiken als de AT-configuratie eenvoudig bereikbaar is. Voedingsspanning van de
  carrierprint, pinout van de 5-polige connector en de firmwarebeperkingen zijn onbekend.

## 8. Gevolgen voor de SFA (SFA-001)
- Een **apart metalen FET-profiel** of beugel moet galvanisch met CHASSIS verbonden zijn. Anders is een doorslag van
  een thermal pad (knoop M/B) een latente fout die de isolatiebewaking niet ziet, en geven twee zulke fouten op
  hetzelfde profiel een bolted pad (TS-SAFE-12).
- **De metalen behuizing is CHASSIS.** Een netgevoede AUX-voeding van klasse I in die behuizing verbindt CHASSIS met
  PE en maakt besluit O-24 ongedaan (dan geldt de rij "PE" uit SFA-001). Eis: AUX-voeding klasse II of extern, en geen
  enkele PE-verbinding naar CHASSIS (TS-SAFE-12).
- Ventilatieopeningen en het vervallen van de IP-eis veranderen bij ≤ 16 V niets aan het schokrisico. Hete
  oppervlakken blijven een aanrakingsrisico (TS-MECH-03).

## 9. Discrepanties met de repository

| # | Handover | Repository | Afhandeling |
|---|---|---|---|
| 1 | koellichaam 2,2 kg (gewogen) | 3,0 kg (A) in O-27 en het AUDIT-001-voorbeeld | `Heatsink.mass`; voorbeeld 6,4 → 8,7 K |
| 2 | "oorspronkelijk negen weerstanden" | niet in de repo; altijd 20 (TS-SYS-01) | geen correctie nodig |
| 3 | ruimte voor 21 weerstanden | LC200 = paar + PCB | 21 posities = 9 cartridges; lip-nesting geeft 10 (§3) |
| 4 | RC-model zonder ESR, kabel, FET | repo heeft ESR (A), kabel, RDS(on) | 222 A / 560 J per weerstand; ideaal model conservatief |
| 5 | HiCap start 14,4 V | worstcase 16 V (25,6 kJ) | geen tegenspraak: bedrijfsreferentie tegenover worstcase |
| 6 | FET's eventueel op apart profiel | ADR-0002: thermal pad naar het koellichaam | PCB boven het paar → koelpad open (O-35); profiel → CHASSIS (TS-SAFE-12) |
| 7 | donorlastscheider | TS-SAFE-06 vraagt een DC-lastscheider in het DUT-pad | GHX5-32P niet geschikt bij 263 A (§6) |
| 8 | GoodWe gedemonteerd | `capabilities.md`: "nog ophalen" | bijgewerkt |

## 10. Blockers en ontbrekende meetgegevens

| HW | Verificatie | Repo | Blokkeert |
|---|---|---|---|
| HW-01 | werkelijke maten van de weerstanden, inclusief breedte en positie van de lippen | O-08, O-26 | layout (lip-nesting!) |
| HW-02 | weerstandswaarde en fabrikant | O-26 | acceptatietest |
| HW-03 | datasheet, pulsbelastbaarheid, R_th wikkeling → behuizing | O-26 | TS-THERM-06, HDA-04 route (a) |
| HW-04 | dikte basisplaat | O-27 | lokale ΔT per puls |
| HW-05 | bruikbaar vlak montagevlak (randzone, bevestigingspunten, groef) | O-34 | **10 cartridges ja/nee** |
| HW-06 | layout 20 weerstanden | O-34, TS-MECH-06 | zagen/boren |
| HW-07 | integratie schakelmatrix | ongewijzigd (§4) | — |
| HW-08 | capaciteit en ESR HiCap | O-32 | afschakelvermogen (HDA-05) |
| HW-09 | kabel-, busbar- en FET-verliezen | O-09, O-35 | — |
| HW-10 | transiënte thermische respons | TS-THERM-05 | inhibitgrenzen |
| HW-11 | geforceerde koeling, hersteltijd | TS-THERM-05 | pulsinterval |
| HW-12 | donorlastscheider | O-25 | alleen ≤ I_e (§6) |
| HW-13 | WiFi-module | — | optioneel |
| HW-14 | ringkernspoelen | — | optioneel |

Eerstvolgende meting met de grootste hefboom: **HW-01 + HW-05** (maten weerstand en bruikbaar vlak). Die beslissen
of 10 cartridges passen, en dus of er gezaagd of geboord kan worden.
