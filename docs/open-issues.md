# Open punten en aannames

| ID | Onderwerp | Wat is nodig | Blokkeert |
|---|---|---|---|
| O-01 | MOSFET-keuze | kandidaten met datasheet en voorraad: zie `docs/components/research-2026-12-09.md`. **Voorkeur 80 V** (IPT012N08N5, goedkoper dan de 60 V-variant; de TVS clampt bij foutstroom > 42 V). **Gekozen in rev. A (C531199, HW-002).** SOA en TVS-pulsanalyse nog te doen | layout, proto |
| O-02 | INA181A2-datasheet | pinout gecontroleerd, in rev. A (C2058784). Nog: uitgangsswing, offset, gain error, bandbreedte en slew (latency 2 µs is een aanname), CMRR | schematic, TS-PROT-02 |
| O-03 | Geïsoleerde DC/DC | B1212S/B2412S-klasse (pin-compatibele parts van andere fabrikanten): rimpel, minimale last 9 mA, nullastspanning (niet gespecificeerd), koppelcapaciteit, CMTI; meten aan twee merken. Rev. A: YLPTEC B2412S-1WR3 (C5369469), minimale last 2 × 2,7 kΩ = 8,9 mA bij 12 V; bij de laagste rail (10,1 V) 7,5 mA, de LDO vult aan (meten) | prototype |
| O-04 | Syncmethode | keuze uit A/B/C (ADR-0003), skew meten aan 2 prototypes | firmware |
| O-05 | Topologie-identificatie | reconstructie zonder hypothese voor n=10, meervoudige fouten, vergelijking met tolerantie | firmware (niet V0.1) |
| O-06 | Zekeringen | worstcase door de cel 2,98 kA (accu) / 3,64 kA (HiCap), externe bypass 4,87 kA (accu) / 6,4 kA (HiCap, ESR 2 mΩ ASSUME). Modulezekering als brandbeveiliging; centrale zekering ≥ 9,6 kA DC tot de ESR gemeten is (≥ 2,8 mΩ → 7,3 kA; HDA-05, O-32); I²t tegenover de FET-SOA | schematic |
| O-07 | Kosten | offerte JLCPCB/PCBWay voor 2, 10 en 20 stuks (setup, extended-onderdelen, THT voor de DC/DC) | batch |
| O-08 | Mechaniek | GoodWe **gedemonteerd** (HW-001); weerstanden ontvangen en meten, printafmetingen bepalen. **Rev. A-plaatsing: 45 × 92 mm dubbelzijdig nodig, ~10 mm langer dan een paar** (HW-002 §6); bus-, zekering- en headerkeuze zijn de hefbomen. Contour na 3D-scan | layout |
| O-09 | Lusinductantie | patchkabels en DUT-kabels meten (aanname 1 µH) | TS-PROT-03/04 |
| O-10 | R_i van de accu | de DUT-accu meten (aanname 5 mΩ); bepaalt de kortsluitstroom en de zekering | O-06 |
| O-11 | V-sense-deler | **rev. A: 1 MΩ/51 kΩ naar VREF, enkelzijdig per knooppunt** (HW-002). Topologieverificatie blijft sluitend met ~2,1 MΩ over een open cel (`test_rev_a_divider_impedance…`); delertolerantie en lek op het prototype meten | proto |
| O-12 | Fijn V_DS-pad | **besloten: optioneel, footprint DNP** (ADR-0007 §8); de schakeling uitwerken als de footprint vastligt | — |
| O-13 | AUX 12 of 24 V | **besloten door de gebruiker: 24 V** (B2412S-klasse). 12 V blijft een alternatieve BOM-configuratie op dezelfde PCB (zelfde SIP-4-pinning). Risico: bij 24 V alleen YLPTEC ruim leverbaar | — |
| O-14 | Licentie | **besloten**: CERN-OHL-W-2.0 / MIT / CC BY 4.0 (`LICENSING.md`) | — |
| O-15 | Daisy-connector | rev. A: BH254V-10P (2 × 5 IDC, 3 A per pin volgens catalogus), pinout voorstel in HW-002 §4.5. Nog: pinrating uit een echte datasheet, kabeldoorsnede (IDC 28 AWG ~2,5 × de weerstand van 24 AWG) | proto |
| O-16 | Kunststof frame | materiaal en afstand tot een weerstand van 100 W (temperatuur van de behuizing meten) | mechaniek |
| O-17 | CDR-001 | **gesloten**: rev. 0.1 (gereconstrueerd) staat in `docs/reviews/CDR-001.md` | — |
| O-18 | Licentieteksten | `LICENSES/` gevuld (12-12-2026); SPDX-headers per bestand nog aanbrengen | — |
| O-19 | Flashlayout | paginagrootte, schrijfbeveiliging en optiebytes van de gekozen STM32; bootloader weigert gereserveerde pagina's | firmware |
| O-20 | Inductantie van de weerstanden | L, M en Z(f) meten; oriëntatie pas daarna vastleggen (TS-EMC) | mechaniek, TVS |
| O-21 | Banaanbus op de PCB | rev. A heeft een M6-padplaatshouder (OPEN). Concreet part ≥ 32 A met geleidende kraag, datasheet; pulskwalificatie (LC200 28 A RMS > 25,6 A gederated) | ADR-0009 |
| O-22 | Shunt | echte 4-polige 0,5 mΩ niet op voorraad; voorkeur Isabellenhütte BVS-M (2-polig, Kelvin-layout volgens fabrikant, 20 ± 50 ppm/K); **gekozen in rev. A** (C466580, footprint met Kelvin-taps volgens de datasheet); tolerantie verifiëren | proto |
| O-23 | INA181 bij 3,3 V | datasheet specificeert bij 5 V; uitgangsswing en settling bij 3,3 V meten, of de INA op 5 V voeden. Rev. A voedt op 3,3 V (3V3A); trip-window ligt 0,37 V binnen beide rails | proto |
| O-24 | CHASSIS aan PE of zwevend | **besloten 09-12-2026: CHASSIS zwevend met isolatiebewaking** (SFA-001: enkelfoutveilig in alle topologieën) | — |
| O-25 | Donormateriaal oude energiemeter en GoodWe | GoodWe-lastscheider **GHX5-32P**: I_e 25 A, I_th 32 A, DC-21B → niet als hoofdscheider bij 263 A (HW-001 §6). **Vraag aan de gebruiker:** moet de scheider na HDA-04 nog onder last schakelen (TS-SAFE-06), of volstaat stroomloos bedienen met voldoende I_cw? Energiemeter nog inventariseren: Santon-schakelaar (DC-rating, afschakelvermogen, kortsluitvastheid), latching relais (DC-geschikt? behoudt zijn toestand bij spanningsverlies), shunt, koper, klemmen. Pas daarna de centrale beveiliging begroten | systeem-BOM |
| O-26 | Datasheet van de weerstanden | typenummer van de bestelde 1,2 Ω / 100 W: spanningsvastheid wikkeling↔behuizing (grens voor de acceptatietest), referentiekoellichaam voor 100 W, TCR, interne thermische weerstand | acceptatietest |
| O-27 | GoodWe-geometrie | massa **gewogen: 2,2 kg** (was 3,0 kg aangenomen). Nog: dikte basisplaat (HW-04), vinoppervlak, fanpositie, legering | TS-THERM-05 |
| O-28 | Plaats van de hoofdzekering bij AC en beide polariteiten | DUT+ bij DC; bij AC of wisselende polariteit beide leidingen of tweepolig (REVIEW-002 C2b) | schematic |
| O-29 | Coördinatie modulezekering ↔ hoofdzekering | back-up-bescherming alleen met een geverifieerde combinatie (fabrikantgegevens, REVIEW-002 M4) | schematic |
| O-30 | Isolatorkanaal voor SYNC | CA-IS3742 (2/2) is vol met TX, DE, RX en HB; SYNC vraagt een vijfde kanaal of een andere aanpak (capability, F-14). **Voorstel rev. A:** SYNC niet over de barrière, trigger via een broadcast-frame (ADR-0003 optie A); de SYNC-lijn blijft doorgelust in de daisy. Veto mogelijk | ADR-0003-aanvulling |
| O-31 | Bereik en resolutie van CH11 | maximum 10P1S bij 16 V = 267 A (±400 A niet afgeleid); moet ook de 3 A van de topologietest oplossen (TS-VER-07) | CH11-keuze |
| O-32 | ESR en capaciteit van de HiCap | DC-ESR van beide modules parallel meten met een stroomstap bij beperkte stroom (bijv. één 0,6 Ω-paar via een handschakelaar, eerst bij verlaagde spanning; spanning Kelvin op de modulepolen met de scoop, stroom met de stroomtang; ESR ≈ ΔV/ΔI direct na de stap). C uit dV/dt bij bekende stroom. Fabrikantgegevens als die er zijn. Bepaalt het dimensionerende afschakelvermogen (≥ 2,8 mΩ → accu) | O-06, TS-PROT-08 |
| O-34 | Bruikbaar montagevlak en layout | vlakke maat binnen groef, bevestigingspunten en randen (HW-05); werkelijke maten en lipbreedte van de weerstanden (HW-01). **10 cartridges passen fysiek** (indeling 3 + 2 × 2 + 3, foto's 12-12-2026; TS-MECH-06). Nog: definitieve posities, bevestiging en lipposities via de 3D-scan | zagen/boren, layout |
| O-35 | FET-koelpad in de layout | met de PCB boven het paar bestaat het thermal-pad-pad naar het koellichaam (ADR-0002) niet vanzelf: PCB-koper (1,4 W per FET bij ≈ 2 mΩ), een beugel, of een apart profiel (dan TS-SAFE-12). Geen redesign zonder meting. Rev. A: PCB-koper, geen beugel | layout, proto |
| O-33 | HiCap in 10P1S na een vastgelopen FET | route (a) pulsenergie van één cel ≥ ½CV² (O-26, TS-THERM-05) of route (b) softwarereactie "alle gezonde cellen aan"; **keuze van de gebruiker** (HDA-04) | TS-SAFE-11 |
| O-36 | Geïsoleerde NTC op de weerstand | de NTC ligt op CHASSIS-potentiaal (TS-SAFE-12): type met isolatie en spanningsvastheid kiezen; telt mee in de isolatiebewaking | layout, proto |
| O-37 | 3D-scan van de assemblage | contour, montagegaten, bus- en lipposities, mechanische steun en de printlengte (rev. A heeft 92 mm nodig, HW-002 §6) | layout |
| O-38 | Primaire 3,3 V tijdens RS-485-zenden | LDO 0,51 W bij 40 mA (aanname); zend-duty bepalen of een kleine buck overwegen; meten op het prototype | proto |

## Eerstvolgende stap (prioriteit volgens HDA-001)
Geen nieuwe functionaliteit. Eerst metingen aan wat er is of binnenkomt:
1. donormateriaal inventariseren (O-25);
2. weerstanden karakteriseren (O-26, O-20, design-freeze #4), met als eerste de maten (HW-01) en het bruikbare vlak (O-34);
3. ESR van de HiCap bepalen (O-32);
4. het GoodWe-koellichaam meten (O-27, TS-THERM-05); de massa is al gewogen (2,2 kg).

Componentselectie en het KiCad-schema voor één cel zijn gestart: LC200 rev. A (HW-002, 12-12-2026). Volgende stap:
schemareview per blad, daarna de 3D-scan (O-37) en de definitieve layout. Open verificatiepunten die wachten op nog
niet ontvangen hardware zijn geen non-conformities (HDA-001).
