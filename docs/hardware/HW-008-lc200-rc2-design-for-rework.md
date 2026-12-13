# HW-008 — LC200 rev. A RC2: Design for Rework (voorstel, 13-12-2026)

Status: **GEACCEPTEERD (Vincent 13-12: harde ontwerpvoorwaarde), geïmplementeerd in RC2.** Implementatie en
compliancematrix: HW-011. Afwijkingen: R4 als 4 × 2512 (besluit Vincent), geen 0 Ω in VREF (HW-011 §1). Bouwt voort op RC1 (HW-007) en RA-001.
RC1 blijft de basis: dit is een laag bovenop dezelfde architectuur, geen nieuw ontwerp.

**Uitgangspunten** (opdracht Vincent/ChatGPT):
- een mogelijke batch van 15 PCBA's, waarvan 2 voor de kwalificatie;
- nog onbekende fouten moeten na productie herstelbaar zijn zonder de batch af te schrijven;
- **geen nieuwe afhankelijkheden in de hardwarebeveiliging;**
- **geen compromis op de isolatiebarrières.**

## 1. Ontwerpregels
1. **Een serie-element (0 Ω, jumper) in een veiligheidspad alleen als de open toestand veilig is.**
   - **Toegestaan:** FAULT → U101 IN− en GATE_EN → U101 IN+. Open houden de interne pull-weerstanden van de UCC27511
     de uitgang laag (IN+ pull-down, IN− pull-up; **VERIFY in de TI-datasheet vóór implementatie**).
   - **Verboden:** OC_N → U502 /PRE. Een open verbinding laat /PRE hoog, en dan is een trip onmogelijk. Hetzelfde geldt
     voor TH_HI/TH_LO en de I_FAST-ingangen van de comparator.
2. **Nooit iets op het Kelvin-paar** (SHUNT_KP/KN, INA_P/N): geen testpad, geen 0 Ω. Meten gebeurt over C201.
3. **Niets over de barrière.** Geen testpads, headers of jumpers in de 4 mm-band. Een testpad hoort bij precies één domein.
4. **Wat de MCU kan aanraken, gaat via een serieweerstand** (RA-001 R3). Die weerstanden zijn meteen de scheidingspunten:
   uitsolderen koppelt de MCU los, zodat de hardwareketen apart te testen is.
5. **Gebruik basic parts van JLCPCB** (0603/1206): geen laadtoeslag voor extended parts. **DNP-footprints kosten niets.**
6. **Externe voeding in een geïsoleerd domein alleen uit een zwevende labvoeding**, en alleen met de module zonder
   celvermogen. Bij elk injectiepunt staat een waarschuwing op de silk.

## 2. Vijf klassen van fouten
| Klasse | Betekenis | RC1/RA-001-voorbeelden | Beleid |
|---|---|---|---|
| 1. Onherstelbaar (PCB) | binnenlagen, barrière, stroombanen, via's, contour, gaten | R1 (koper rond de gaten), R2 (padpositie), barrière bij PS401 | **moet vóór bestelling kloppen**; daarom RC2 en de proefpas |
| 2. Herstelbare hardware | onderdeel wisselen, bodge-draad, DNP plaatsen | R4 (weerstanden), R8 (pull-up), O-39 (TVS/snubber), R-1 (R102/C201) | footprints en reworkpads reserveren |
| 3. Configureerbaar | waarde of jumper kiezen zonder snijden | R6 (bias), terminatie, gate-weerstand, filter, 0 Ω-keuzes | 0 Ω-keuzes, soldeerjumpers |
| 4. Firmware | gedrag in software | R7 (/CLR alleen als puls), R8 (RX uit tijdens zenden), drempels NTC/PDM/heartbeat | vastleggen als firmware-eis met test |
| 5. Mechanisch | behuizing, isolatievel, koeling | R2 (draadgeleiding, deels), R5 (hitteschild), R10 (isolatieplaat), R13, R20 | ontwerpinput klembehuizing |

R2 is maar beperkt herstelbaar. Een geïsoleerde 2,5 mm²-draad vanaf de bovenzijde van J103/J105 over de printrand is
voor één prototype een noodgreep, niet voor 15 stuks.

## 3. Maatregelen per functioneel blok
**B** = bestukt (basic part), **D** = DNP-footprint, **T** = testpad (geen BOM).

| Blok | Maatregel | Onderdelen | Open/afwezig veilig? | Winst |
|---|---|---|---|---|
| **Gate drive** | 0 Ω in FAULT → IN− en in GATE_EN → IN+; testpads aan beide zijden | 2 B, 4 T | ja (regel 1, VERIFY) | driver los te testen; IN+ op de bank extern aan te sturen, **alleen zonder celvermogen** |
| | 0 Ω tussen 12V_ISO en de driver-VDD (vóór C101) | 1 B | ja (geen VDD: UVLO, uitgang laag) | stroom van de driver meetbaar; driver apart te voeden |
| | testpads GATE_H, GATE_L, ISO_DRV_GND | 3 T | — | turn-on/turn-off apart met de scoop (R-1) |
| **Vermogenstrap** | DNP-RC-snubber over D101 (1210 C + 1206 R) | 2 D | ja | O-39-remedie zonder respin |
| **Trip-keten** | testpads TH_HI, TH_LO, UV_DIV, UVLO_OK, HB_OK, GATE_EN, GATE_CMD | 7 T | — | elke node te meten en te forceren zonder snijden |
| | /CLR-optie: 0 Ω (huidig gedrag) plus DNP-RC voor flankkoppeling (R7) | 1 B, 2 D | ja (0 Ω weg en RC bestukt: alleen een flank wist de latch) | auto-retry-risico achteraf weg te nemen |
| **Meting** | 0 Ω tussen de VREF-buffer en het VREF-net, met testpad | 1 B, 1 T | n.v.t. (meetpad, geen trip-afhankelijkheid via de MCU) | externe referentie te injecteren; de VREF-fout van R3 te isoleren |
| | reservekanaal U203 (VDSF_SPARE, al DNP) naar een padrij | 0 | — | extra analoog kanaal |
| **MCU** | 10 kΩ in serie op FAULT, UV_DIV, VREF, HB_ISO, HB_OK, UVLO_OK (= RA-001 R3) | 6 B | ja: MCU losgekoppeld, hardware werkt door | R3 opgelost én MCU per lijn los te koppelen |
| | padrij 2 × 4, 1,27 mm (DNP): de 6 vrije pinnen PB9, PC14, PC15, PB2, PC6, PA11 plus 3V3_ISO en ISO_DGND | 1 D | — | reserve-I/O voor bodge of uitbreiding. ADC op PB2/PA11: **VERIFY** in de pin-tabel van ST |
| | SWD J601 bestukken in plaats van DNP | 1 B | — | herprogrammeren zonder USB op celpotentiaal |
| **Communicatie (SYS)** | bias 390 Ω (R6), pull-up RX_SYS (R8) | 0 + 1 B | ja | R6/R8 opgelost |
| | testpads TX/RX/DE aan beide zijden van U301 | 6 T | — | storingen links en rechts van de isolator te scheiden |
| **Voeding** | 0 Ω op de uitgang van U401 (3V3_ISO) en U402 (3V3_SYS), met testpad aan de railzijde | 2 B, 2 T | ja (rail zonder voeding = module uit) | rail extern te voeden, regelaar apart te testen |
| | R4: 6 × 1206 in plaats van 4 (≤ 0,25 W per weerstand bij kortsluiting op de LDO-uitgang; waarde nog te kiezen) | 2 B | — | R4 opgelost |
| | DNP-footprint voor een 78xx-compatibele schakelmodule (SIP-3), AUX24_MOD → LDOP_IN, met 0 Ω-keuze | 1 D, 1 B | ja | primaire LDO achteraf te vervangen als R4/R5 thermisch tegenvalt |
| | testpads AUX24_MOD, LDOP_IN, 3V3A, en per massanet één scoopmassa (SYS_GND, ISO_AGND, ISO_DGND) | 6 T | elk testpad binnen zijn eigen domein | — |
| **Thermiek** | DNP-footprint voor een 0603-NTC met deler op de print onder de MCU, naar een reserve-ADC-pin | 2 D | — | R5 meetbaar zonder thermokoppel |

**Totaal:**
- **18 bestukte posities:** 6 × 10 kΩ (R3), 8 × 0 Ω, 1 × 10 kΩ pull-up, 2 × 1206 (R4), SWD-header J601;
- **8 DNP-footprints:** snubber 2, /CLR-RC 2, padrij 1, SIP-3-module 1, NTC met deler 2;
- **29 nieuwe testpads**, samen met de 8 bestaande 37.

## 4. Kosten en oppervlak
| Post | Waarde | Bron |
|---|---|---|
| Extra onderdelen per print | ~$0,04 (0603 à $0,0017–0,002, 1206 à $0,005) | JLCPCB-API 13-12 (C21189 0 Ω, C25804 10 kΩ, C23151 390 Ω; basic) |
| Soldeerpunten | ~$0,05–0,10 per print | ESTIMATE |
| SWD-header J601 bestukt | prijs nog op te vragen (THT, handmontage) | — |
| Laadtoeslag extended parts | **$0** (alleen basic parts) | regel 5 |
| **Totaal voor 15 prints** | **~$2–3** | ESTIMATE |
| Oppervlak | ~300 mm² courtyard, ~450 mm² inclusief routing | schatting: 0603 ≈ 5–6 mm², testpad ≈ 3 mm², SIP-3 ≈ 90 mm² |
| Beschikbaar | celdomein 46 % bezet (2400 mm²), SYS-domein 63 % (1250 mm²); voorstel B (+10 mm) geeft ~500 mm² extra | courtyardmeting op RC1 |

## 5. Verbetering van de herstelbaarheid
| Maat | RC1 | RC2-voorstel |
|---|---|---|
| Testpads op functionele nodes | 8 | 37 |
| Scheidingspunten zonder snijden (0 Ω, serie-R, jumper) | 3 (RS-485-jumpers) | 17 (3 + 8 × 0 Ω + 6 × serie-R) |
| Blokken apart te testen (driver, trip, meting, MCU, comm, voeding) | 0 van 6 | 6 van 6 |
| RA-001-punten die er een herstelpad bij krijgen | — | R3, R4, R5 (meetbaar), R6, R7, R8, R9 (meetbaar, scheidbaar), R-1/R11 (scoop op GATE_H/L), O-39 (snubber) |
| Onherstelbaar na productie | R1, R2, barrière, stroombanen | dezelfde klasse 1: **daarom die vóór bestelling oplossen** |

## 6. Wat niet herstelbaar is en dus vóór bestelling moet kloppen
Binnenlagen en koper rond de gaten (R1), padposities en contour (R2, proefpas), de barrière, stroombanen en via's, het
AUX-bereik tegenover PS401 (R21), en de trip-keten (OC_N, drempels, latch) als geheel. Daar helpt geen DfR-maatregel
tegen. Daarvoor dienen de proefpas, RA-001 en de review.

## 7. Open vóór implementatie
1. UCC27511: interne pull-weerstanden van IN+ en IN− (regel 1) uit de TI-datasheet.
2. STM32C031K6: welke reservepinnen ADC kunnen (pin-tabel van ST).
3. R4: aantal en waarde van de 1206-weerstanden; LDO-maximum opnieuw rekenen met de test.
4. Akkoord van Vincent op HW-008, de proefpas (R2) en de AUX-bron (R21). Daarna RC2 in één keer: schema, layout,
   routing, RA-001-tests van xfail naar groen, en een nieuw bestelpakket.
