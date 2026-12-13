# HW-009 — Architectuurstudie LC200: monolithisch, twee lagen of drie lagen (13-12-2026)

Status: **studie, geen implementatie.** Opdracht van Vincent via PR #3. Besluitvoorstel: ADR-0015. Geen wijziging aan
RC2, geen bestelling.

**Doel:** systematische ontwerpfouten bij een batch van 15 herstelbaar maken zonder alles af te schrijven. Het gaat niet
om het vervangen van chips van $1 wegens slijtage.

**Bron van de getallen:**
- `hardware/lc200/kicad/tools/stack_study.py`, gerekend op de echte RC1-netlijst en de JLCPCB-prijssnapshot;
- tests in `tests/test_stack_study.py`;
- fabricage-, setup-, connector- en verzendkosten zijn **ESTIMATE**.

## 1. Varianten
- **A — monolithisch RC2 met Design for Rework** (HW-008): één print, 4 lagen.
- **B — vermogensprint met één controllerprint** erboven.
- **C — vermogensprint, analoge print en digitale print.**

## 2. Waar de functies horen (geldt voor B en C)
Eis van Vincent: de onderste print schakelt zelfstandig veilig uit, ook zonder bovenprints of met defecte bovenprints.
Geen snelle gate- of Kelvin-signalen over een header. Daaruit volgt dat **de hele beveiligingsketen op de vermogensprint
staat**:

| Functie | Print | Reden |
|---|---|---|
| Q101/Q102, shunt, D101, aansluitingen, NTC-pads | vermogen | stroom, mechaniek |
| Gate driver U101, R101/R102, DZ101 | vermogen | snelle gate-lus kort houden |
| Kelvin-filter, INA181 (I_FAST) | vermogen | Kelvin-paar nooit over een header |
| VREF (kanaal 1 van U202), TLV1704-drempels, latch, AND-poort, UVLO, heartbeat-pomp | vermogen | trip autonoom; VREF voedt INA en drempels |
| Spanningsdelers en buffers (U202), NTC-delers | vermogen | U202 levert ook VREF; delers op buspotentiaal |
| 3V3_ISO/3V3A (U401, FB401), sterpunt NT401 | vermogen | voeding van de trip-logica |
| **PS401** (AUX 24 V → 12V_ISO), primaire LDO, RS-485, isolator U301, daisy J301/J302 | **controller** | SYS-domein volledig van de vermogensprint af |
| MCU U601, SWD, LED's | controller | vervangbaar |

**Gevolg:** in B heeft de vermogensprint **geen SYS-domein en geen barrière meer**. Dat maakt RA-001 R1 eenvoudiger: alleen
nog keep-outs van cel naar CHASSIS rond de gaten, geen SYS/cel-overbrugging. De barrière verhuist naar de controllerprint.

## 3. Blokdiagrammen (conceptueel)
```
Variant B                                        Variant C
┌───────────── controller (2L) ─────────────┐    ┌──────── digitaal (2L) ────────┐
│ SYS: J301/J302 daisy ─ SP3485 ─┐  LDO      │    │ SYS: daisy, RS-485, PS401     │
│        AUX24 ─ PS401 ─┐        │ U301 (iso)│    │ ║ barrière ║ MCU, SWD        │
│ ══════ barrière ══════╪════════╪══════════ │    └──────┬───────────────┬────────┘
│ cel:  12V_ISO ↓       │      MCU, SWD, LED │           │ 11 netten     │ 7+1 netten
└───────────────┬─────────────────────────────┘    ┌──────┴── analoog (2L) ┴────────┐
                │ 2 × 13, 19 netten                 │ deler-RC's, NTC-delers, U203   │
┌───────────────┴──── vermogen (4L) ──────────┐    └──────┬────────────────────────┘
│ cel: U401 3V3 ─ trip (TLV1704, latch, AND)  │           │ 13 netten (incl. VS_A/B/DA!)
│      VREF ─ INA181 ─ Kelvin ─ RS101         │    ┌──────┴──── vermogen (4L) ──────┐
│      UCC27511 ─ Q101/Q102, D101             │    │ als B, zonder MCU-zijde        │
│      J101–J106, NTC-pads onder              │    └────────────────────────────────┘
└─────────────────────────────────────────────┘
```

## 4. Interface en pin-budget (uit de netlijst)
**B, vermogen ↔ controller: 19 netten, pin-budget 25 → header 2 × 13** (2 extra massapinnen per massanet, 4 reserve):

| Richting | Netten |
|---|---|
| naar beneden (voeding/commando) | 12V_ISO, GATE_CMD, FAULT_CLR_N, HB_ISO |
| naar boven (status) | FAULT, HB_OK, UVLO_OK |
| naar boven (ADC) | I_ADC, V_A_ADC, V_DA_ADC, V_B_ADC, VDSF_ADC, NTC1/2/3_ADC, UV_DIV, VREF |
| voeding/massa | 3V3_ISO (naar boven), ISO_DGND |

**C:** vier groepen (11 + 13 + 7 + 1 netten). Het netstuk analoog ↔ vermogen bevat **VS_A, VS_B en VS_DA**: de
Kelvin-spanningsmeetlijnen op buspotentiaal. Ook de hoogohmige delerknooppunten (1 MΩ) zouden over een header gaan.

**Regels voor de interface:**
1. Elk net dat de vermogensprint binnenkomt, heeft **daar** zijn veilige afsluiting (`test_b_power_board_is_safe_without_the_controller`):
   - GATE_CMD heeft een pull-down;
   - FAULT_CLR_N heeft een pull-up, dus de latch blijft gezet;
   - HB_ISO is AC-gekoppeld naar een ladingspomp, zodat een vast niveau geen heartbeat is;
   - zonder 12V_ISO staat de driver in UVLO.
2. De serieweerstanden van RA-001 R3 staan **op de vermogensprint**, zodat een verkeerde bovenprint de veiligheidsnodes
   niet kan overstemmen.
3. RA-001 R7 (RC op /CLR) wordt **verplicht**: een defecte bovenprint met FAULT_CLR_N laag mag geen auto-retry geven.
4. **Poka-yoke:**
   - gesloten (shrouded) header met codering;
   - asymmetrisch patroon van de afstandhouders;
   - 12V_ISO aan één uiteinde, omringd door massapinnen, zodat een verschoven insteek geen 12 V op 3,3 V-logica zet;
   - **kunststof** afstandhouders (geen galvanische verbinding via de montage).

## 5. Faalgedrag van de vermogensprint
| Toestand bovenprint | Resultaat | Grond |
|---|---|---|
| ontbreekt / spanningsloos | gate uit | geen 12V_ISO → UVLO van de UCC27511; R103 houdt de gate laag |
| verkeerd geplaatst | gate uit, mits gecodeerd | poka-yoke (regel 4); zonder codering: schade mogelijk |
| defect, GATE_CMD hoog en heartbeat goed | gate **aan**: dat is zijn functie | **overstroomtrip, latch en UVLO blijven werken**; die kan een bovenprint niet uitschakelen (R3-weerstanden, isolatoruitgang dominant) |
| defect, FAULT_CLR_N blijvend laag | latch alleen via flank te wissen | RC op /CLR (regel 3) |
| firmwarefout | als hierboven | geen firmware-bypass van de trip |

Restrisico in alle varianten, ook in A: een bovenprint met een defecte isolator plus een MCU die HB_ISO via de
serieweerstand pulseert, kan een heartbeat nabootsen. De trip blijft dan wel werken.

## 6. Vergelijking
| Criterium | A monolithisch + DfR | B twee lagen | C drie lagen |
|---|---|---|---|
| **15 sets** (onderdelen API, rest ESTIMATE) | **$326–386** ($22–26/set) | $355–457 ($24–30/set) | $380–524 ($25–35/set) |
| Laadtoeslag extended parts | 20 | 21 (TPS70933 op beide prints) | 21 |
| Respin bij een fout in de **controller** | $317–373 (hele print) | **$123–161** | $123–161 |
| Respin bij een fout in de **vermogenstrap** | $317–373 | $236–291 | $235–290 |
| Lagen en koper | 4L | vermogen 4L, controller 2L | 4L + 2L + 2L |
| Hoogte boven de vermogensprint (ASSUME: socket 8,5 mm, afstand ~11 mm; IDC volgens het KiCad-model 9,2 mm + stekker ~10 mm) | ~20 mm | ~33 mm | ~45 mm |
| Snelle/Kelvin-signalen over een header | n.v.t. | **geen** | VS_A/B/DA en 1 MΩ-knooppunten |
| Connectors in het signaalpad | 0 | 1 niveau, 26 pinnen | 2 niveaus |
| EMC | kortste lussen | interface traag + ADC met massapinnen ertussen; aanvaardbaar | hoogohmige analoge knooppunten over headers: slechtst |
| Thermiek (R5) | MCU 1–2 mm boven de weerstanden | **MCU ~12–13 mm hoger** (~14–15 mm boven de profielen), R5 grotendeels weg; de controller dekt het bovenvlak van de vermogensprint deels af (niet boven de FET's plaatsen) | idem, maar met een extra laag |
| Isolatie (R1) | barrière en gaten op één print | **geen SYS op de vermogensprint**; barrière op de 2L-controller | idem |
| Assemblage | 1 PCBA-order | 2 PCBA-orders, header THT | 3 orders |
| Debug | SWD op celpotentiaal | idem (nooit USB op het celdomein) | idem |

**Opbrengst van B tegenover A:**
- B kost ~$30–70 meer voor 15 sets.
- Een fout in de controller kost dan ~$190–210 minder om te herstellen.
- B is dus terugverdiend zodra de kans op minstens één controllerrespin groter is dan ~15–35 %.
- In RC1 lagen 5 van de 8 vóór-bestelling-punten van RA-001 (R4, R6, R8, R19, R21) aan de controllerkant. Dat maakt
  die kans voor een eerste revisie geloofwaardig groot.

## 7. Welke fouten nog een respin van de vermogensprint vragen (B)
R1 (keep-out rond de gaten), R2 (padposities en contour), de trip-keten (drempels, latch, OC_N), de Kelvin- en gate-lay-out
(R-1), stroombanen en thermiek (R12, R14), D101/snubber (O-39, deels opgevangen met een DNP-snubber).

Naar de **vervangbare** controller verhuizen: R4 (primaire LDO), R6/R8 (RS-485), R19 (MCU-pinnen), R21 (PS401) en R5
(MCU-temperatuur). R3 wordt opgelost door de interfaceregel op de vermogensprint.

## 8. Commerciële bouwblokken
Alleen waar ze aantoonbaar passen:
- **PS401** is al een module (SIP-4) en blijft dat. Een voetje is mogelijk.
- **Standaard 2,54 mm-headers met socket** voor de stack.
- **Niet:** MCU-printjes met USB (Black Pill e.d.): USB op celpotentiaal. Ook niet: RS-485-modules met een vaste
  120 Ω-terminatie of niet-geïsoleerde DC/DC-modules (HW-008-discussie).

## 9. Voorlopige mechanische envelop
- **Vermogensprint:** zoals RC1/voorstel B, 50 × ~117 mm.
- **Controller (B):**
  - courtyard van de toegewezen onderdelen 1086 mm², bij ~50 % vulling ~2200 mm², dus **ca. 50 × 45 mm**;
  - boven het middengebied plaatsen, **niet** boven J101/J102 (vrije ruimte voor M6-sleutel en kabelschoen), niet boven
    J103–J106 en niet boven de FET's;
  - daisy J301/J302 bovenop, goed bereikbaar.
- **Hoogte:** B vraagt ~33 mm boven de vermogensprint (met de IDC-stekker). **Nog door Vincent te bevestigen.**

## 9a. FET-koellichamen tussen vermogensprint en controller (vraag Vincent, 13-12)
Idee: lange pinnen tussen de prints, zodat er kleine koellichamen op Q101/Q102 passen.

**Uitgangspunt:**
- maximaal 28,0 A DC en 39,6 A piek per cel (CA-44);
- beide FET's staan in serie (back-to-back), dus elke FET voert de volle stroom;
- 28² × 2 mΩ = **1,57 W per FET**, ~3,1 W samen;
- op het referentiebord van de datasheet geeft dat ~63 K (`test_continuous_worst_case_fet_loss…`).

**Bevindingen:**
1. **De TOLL is een behuizing die naar onderen koelt.** R_thJC = 0,4 K/W geldt voor de draintab aan de onderkant. De
   bovenkant is moldmassa; de datasheet geeft daarvoor geen R_th. Een koellichaam bovenop helpt dus weinig, en hoeveel
   is onbekend. Voor bovenkoeling zou een andere behuizing nodig zijn (top-side cooled, bijvoorbeeld TOLT). Daar ligt
   de drain bovenop, op celpotentiaal. Dat vraagt een nieuwe componentselectie en een isolerende pad.
2. **TS-SAFE-12:** elk metaal in thermisch contact met een FET hoort aan CHASSIS en valt onder de isolatiebewaking.
   Een zwevend koellichaampje is dus niet toegestaan. Een koellichaam met een CHASSIS-draad in de stack staat met
   kruip- en luchtwegen tegenover celkoper op beide prints. Dat is hetzelfde probleem als RA-001 R1, maar dan in de
   Z-as.
3. **Warmte onder de controller** brengt het MCU-temperatuurprobleem (R5) terug, dat B juist wegnam.
4. **De beste route bestaat al:** CA-33, de B.Mask-vensters onder Q101/Q102 met een isolerende gap pad naar de
   klembehuizing (CHASSIS). Dat is het pad met de laagste R_th, en het is de enige route die TS-SAFE-12 al volgt.

**Voorstel:**
- geen koellichamen in de stack ontwerpen;
- de hoogte tussen de prints wel vrij houden (≥ ~10 mm boven Q101/Q102, geen controller boven de FET's; §9);
- eerst O-35 meten (IR, 28 A continu op het prototype);
- als de FET's dan te warm worden: eerst de CA-33-gap-pad, en pas daarna een koellichaam aan CHASSIS of een TOLT;
- lange pinnen (stacking header) zijn voor de trage interface geen probleem.

## 10. Aanbeveling
1. **C niet.** De middelste print is vrijwel leeg ($0,06 aan onderdelen). Alles van waarde zit vast aan VREF/I_FAST en
   hoort op de vermogensprint. C zou de Kelvin-spanningsmeting en hoogohmige knooppunten over headers voeren.
2. **B als de hoogte het toelaat (≥ ~35 mm boven de vermogensprint).** Het ontwerp scheidt de vervangbare controller van de
   autonoom veilige vermogensprint. De regels van HW-008 gelden op beide prints.
3. **Anders A** (monolithisch RC2 met HW-008). Dat is goedkoper en lager, maar een controllerfout kost dan een hele print.
4. In alle gevallen vóór bestelling: RA-001 R1/R2/R21 en de proefpas.

Beslissing: Vincent (ADR-0015).
