# Intended use — eMeSiX-LVLR Thunderstruck

Vastgesteld door de gebruiker op 09-12-2026. Audits, reviews en requirements worden aan deze scope getoetst.
**Een audit verbetert het ontwerp, maar herschrijft niet ongemerkt de productspecificatie.**

## Primair
- Hobby- en laboratoriuminstrument.
- Programmeerbare laagspanningsbelasting.
- **Simulatie van startmotorbelasting** voor de ontwikkeling en verificatie van de HiCap-starterbooster van eMeSiX-Bike.
- Dynamische belasting en kortdurende hoge stromen.
- Budgetdoel **€500**.
- Hergebruik van beschikbare componenten (donormateriaal) waar dat technisch verantwoord is.

## Spanningsbereik rev. A (besluit 09-12-2026)
- **0–16 V DC (beide polariteiten) en 0–16 V RMS AC** (TS-SYS-05). De HiCap-module (2 × 16 V / 100 F) wordt **parallel** aangesloten: 16 V / 200 F.
- **"ELV tot 60 V, korte bursts"** is een gewenste **toekomstige uitbreiding die rev. A niet ondersteunt**: TVS (SMCJ26CA begint rond 29–32 V te geleiden), V_DS, V-sense-deler, INA181-common-mode (max 26 V) en isolatieafstanden zijn op 16 V gedimensioneerd. Boven de stand-off (26 V) is het lek van de TVS niet meer gespecificeerd; vanaf de breakdown (≥ 28,9 V, VERIFY) beschadigt een bron die stroom kan leveren de TVS van elke uitgeschakelde cel, ongeacht de FET-toestand (TS-SAFE-10). De 24 V-acculader is daarom geen DUT in rev. A.

## Secundair
- Accucapaciteitstests.
- Dynamische belastingsprofielen.
- Universele geïsoleerde AC/DC-schakelmodule (ADR-0009).
- Extra regelmodi (discreet CC/CV/CP/CR, laagfrequente PDM, thermische load balancing) en diagnostiek, **voor zover de bestaande hardware dat ondersteunt**.

## Niet vereist
- 2 kW continue dissipatie. 2 kW is het nominale weerstandsvermogen, geen claim van continue koeling.
- Hoogfrequente PWM.
- Lineaire elektronische belasting.
- 600 V-belastingsbereik.
- Gelijkwaardigheid aan commerciële elektronische belastingsinstrumenten.
- Formele IEC 61010-certificering. De veiligheidsprincipes (onder meer single fault condition) dienen wel als ontwerpreferentie.

## Ontwerpregel
*Een nieuwe feature wordt bij voorkeur eerst met bestaande hardware gerealiseerd. Uitbreiding van de BOM vereist
een aantoonbare functionele noodzaak.* Er wordt geen hardware toegevoegd alleen om een auditbevinding
administratief te sluiten.

**Scope creep tegenover functionele optimalisatie:** extra hardware is scope creep en moet worden onderbouwd.
Extra software op aanwezige hardware is functionele optimalisatie en is toegestaan, mits de hardware er
aantoonbaar geschikt voor is (TS-CAP-01).
