# Design freeze criteria (hardware rev. A)

De hardwarearchitectuur wordt niet bevroren omdat er te veel goede ideeën zijn, maar **zodra er voldoende
zekerheid is dat de hardware die ideeën aankan.** De firmwarefunctionaliteit mag later groeien.

| # | Criterium | Bron | Status |
|---|---|---|---|
| 1 | Capability review (TS-CAP-01): timers voor PDM, ADC-trigger via SYNC, gate-driver-pad bij herhaald schakelen, RS-485-bandbreedte, reserve-ADC/GPIO, testpunten, flashbudget, gecontroleerd tegen de pinout van de gekozen STM32 | CDR F-14 | OPEN |
| 2 | Isolatiebewaking (schakelbare brug) en hardware-interlock voor alle modules opgenomen in het schema | TS-SAFE-02/04 | OPEN |
| 3 | Minimale V_DS uit de TVS-pulsanalyse | TS-PWR-05 | OPEN |
| 4 | Acceptatietest van de weerstanden: R (4-draads), isolatie (binnen de datasheetgrens), L/M, thermiek | O-26, TS-EMC | OPEN |
| 5 | Eerste thermische karakterisering van het GoodWe-koellichaam (puls + continu) | TS-THERM-05 | OPEN (massa gewogen: 2,2 kg) |
| 11 | Layout van 10 cartridges bevestigd met gemeten maten (weerstand + bruikbaar vlak) en het FET-koelpad gekozen | TS-MECH-06, O-34, O-35 | OPEN |
| 6 | Banaanbus op de PCB gekozen (datasheet ≥ 32 A) en mechanisch maatvast met het frame | ADR-0009, O-21 | OPEN |
| 7 | Systeem-BOM binnen €500 met donormateriaal gekwalificeerd of vervangen | `docs/components/system-bom.md` | OPEN |
| 8 | Besluiten AUX 12/24 V (O-13) en CHASSIS/PE (O-24) | — | **besloten**: CHASSIS zwevend en bewaakt; AUX 24 V (12 V als alternatieve BOM-configuratie) |
| 9 | Afschakelvermogen centrale beveiliging tegen de zwaarste toegelaten bron, na de ESR-meting van de HiCap | HDA-05, O-32 | OPEN |
| 10 | Toelating HiCap in 10P1S na een vastgelopen FET | HDA-04, O-33 | OPEN (MSP zou dit sluiten, ADR-0011 voorstel) |
| 12 | Besluiten van de architectuursynchronisatie (D-01…D-15), in het bijzonder MSP ja/nee en de definitie van de RSP | SYNC-001, O-40 | OPEN |
| 13 | HDA-002-schemacorrecties in LC200 rev. A doorgevoerd (CA-33 reservering koelvlak, CA-35 LDO, CA-40 DNP-footprints) + ERC/netlijst opnieuw groen | HDA-002, D-12 | OPEN |
| 14 | TVS-clamp bij werkelijke foutstroom bekend (cel en MSP) | O-39 | OPEN (prototypeblocker) |

## Stand 16-12-2026: LC200 RC2 bevroren
**LC200 RC2 is bevroren op besluit van Vincent, niet omdat alle criteria gesloten zijn.** Het risico is bewust
geaccepteerd met de vrijgave in drie stappen (15 fabriceren → 2 kwalificeren → 13 vrijgeven; ADR-0007 §10). De open
criteria worden aangetoond bij de kwalificatie of op systeemniveau (de hoofdcontroller).

| # | Stand voor LC200 RC2 |
|---|---|
| 1 | Deels: STM32C031K6T6 gekozen op ADC-kanalen, timers en I/O (HW-002 §1); reserve-I/O en testpads aanwezig (`test_controller_options_and_reserve_io`, HW-011). Een formele capability review met firmware ontbreekt → OPEN |
| 2 | Systeemniveau, niet in de LC200 → OPEN voor de hoofdcontroller (`HANDOVER-MAIN-CONTROLLER.md` §3) |
| 3 | OPEN, kwalificatie C-5 (80 V-klasse gekozen, minimumrating niet bewezen) |
| 4, 5 | OPEN (fysieke metingen) |
| 6 | OPEN: inkoop I-3 vóór de bestelling, kwalificatie C-7. De M6-torens liggen vast |
| 7, 9, 10, 12 | OPEN; systeemniveau (D-01…D-15 bewust open voor de nieuwe fase) |
| 8 | besloten (ongewijzigd) |
| 11 | Deels: 10 cartridges fysiek aangetoond (foto's 12-12), contour 50 × 82,5 na de proefpassing (HW-014). Definitieve posities na meting of scan van het vlak → OPEN |
| 13 | **Gedaan in RC2:** CA-33 (maskervensters FET's), CA-35 (4 × 100 Ω), CA-40 (DNP-footprints); ERC 0/0 op beide schema's |
| 14 | OPEN (= 3), kwalificatie C-5 |

Na de freeze: 2 prototypes → elektrische, thermische en metrologische kwalificatie → pas dan een batch.
