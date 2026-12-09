# Open punten en aannames

| ID | Onderwerp | Wat is nodig | Blokkeert |
|---|---|---|---|
| O-01 | MOSFET-keuze | 60 V, ≤ 4 mΩ warm per stuk, TOLL/D2PAK-7, SOA bij ~42 V × 100 A × 3 µs, LCSC-voorraad en prijs | schematic |
| O-02 | INA181A2-datasheet | uitgangsswing, offset, gain error, bandbreedte en slew (latency 2 µs is een aanname), CMRR | schematic, TS-PROT-02 |
| O-03 | Geïsoleerde DC/DC | B0512S-1WR3: rimpel, minimale last, koppelcapaciteit, CMTI; meting aan een TZT-kloon tegenover de Mornsun | prototype |
| O-04 | Syncmethode | keuze uit A/B/C (ADR-0003), skew meten aan 2 prototypes | firmware |
| O-05 | Topologie-identificatie | reconstructie zonder hypothese voor n=10, meervoudige fouten, vergelijking met tolerantie | firmware (niet V0.1) |
| O-06 | Zekeringen | DC-afschakelvermogen > 1,24 kA bij 826 A beschikbaar (ASSUME R_i); I²t tegenover de FET-SOA; centrale hoofdzekering of contactor | schematic |
| O-07 | Kosten | offerte JLCPCB/PCBWay voor 2, 10 en 20 stuks (setup, extended-onderdelen, THT voor de DC/DC) | batch |
| O-08 | Mechaniek | weerstanden ontvangen, GoodWe demonteren, maat van het koellichaam en de printafmetingen bepalen (30 × 65 is het doel, ~40 × 70 realistisch) | layout |
| O-09 | Lusinductantie | patchkabels en DUT-kabels meten (aanname 1 µH) | TS-PROT-03/04 |
| O-10 | R_i van de accu | de DUT-accu meten (aanname 5 mΩ); bepaalt de kortsluitstroom en de zekering | O-06 |
| O-11 | V-sense-deler | definitieve impedantie (beïnvloedt de off-state-signatuur in ADR-0005 en het lekverlies) | schematic |
| O-12 | Fijn V_DS-pad | opamp/clampschakeling ±200 mV, overleeft 30 V; is de meerwaarde de kosten waard? | schematic |

## Eerstvolgende stap
Componentselectie (O-01, O-02, O-03, O-06) met gecontroleerde datasheets en LCSC-voorraad. Daarna het
KiCad-project voor één cel, met hiërarchische sheets en de massanetten uit ADR-0002.
