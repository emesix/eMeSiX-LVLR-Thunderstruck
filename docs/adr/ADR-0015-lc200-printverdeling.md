# ADR-0015 — Printverdeling LC200: autonome vermogensprint met vervangbare controller

Status: **Aanvaard** door Vincent (13-12-2026, besluitenlijst "LC200 RC2 — Ontwerpbeslissingen"). Uitwerking: HW-010. Studie: HW-009. Model: `hardware/lc200/kicad/tools/stack_study.py`, tests
`tests/test_stack_study.py`. Beslissing: Vincent.

## Context
Een batch van 15 PCBA's moet bestand zijn tegen nog onbekende systematische fouten (RA-001, HW-008). Vincent liet drie
varianten onderzoeken:
- **A:** monolithisch, met Design for Rework;
- **B:** vermogensprint met één controllerprint;
- **C:** vermogensprint, analoge print en digitale print.

## Besluit (voorstel)
1. **De vermogensprint is autonoom veilig.** Daarop staan:
   - schakelaar, shunt en Kelvin-filter;
   - INA181 en VREF;
   - comparator-trip, latch, AND-poort, UVLO en heartbeat-pomp;
   - gate driver;
   - spanningsdelers en buffers, NTC-delers en de 3V3-rails van de trip-logica.

   Zonder bovenprint, met een spanningsloze of met een defecte bovenprint blijft de gate uit, of blijft de trip werken.
   Een bovenprint kan de trip, de latch en de UVLO niet uitschakelen.
2. **Geen gate-, Kelvin- of bus-sense-signalen over een header.** De interface draagt alleen trage commando's, status,
   ADC-signalen met lage impedantie, 12V_ISO naar beneden en 3V3_ISO naar boven: 19 netten, header 2 × 13.
3. **Interfaceregels:**
   - veilige afsluiting van elk binnenkomend net op de vermogensprint;
   - de serieweerstanden van RA-001 R3 aan de kant van de vermogensprint;
   - een verplichte RC op /CLR (R7);
   - codering, en 12V_ISO aan een uiteinde tussen massapinnen;
   - kunststof afstandhouders.
4. **Variant B** (twee lagen) als de beschikbare hoogte ≥ ~35 mm boven de vermogensprint is. Anders **variant A**
   (monolithisch RC2 met HW-008). **Variant C wordt afgewezen**: de middelste print is vrijwel leeg en zou de
   Kelvin-spanningsmeting (ADR-0009 #4) en hoogohmige knooppunten over headers voeren.
5. In B gaat het SYS-domein (daisy, RS-485, isolator, PS401, primaire LDO) volledig naar de controller. De vermogensprint
   wordt één celdomein plus CHASSIS-montage.

## Gevolgen
- **B kost** ~$30–70 meer voor 15 sets ($355–457 tegenover $326–386, ESTIMATE). Een controllerfout kost dan $123–161
  in plaats van $317–373. Een fout in de vermogenstrap kost nog $236–291.
- **Respin van de vermogensprint blijft nodig bij:** padposities en contour, keep-outs rond de gaten, de trip-keten,
  de Kelvin- en gate-lay-out, en stroombanen of thermiek. Daarom blijven de proefpas en RA-001 vóór elke bestelling
  verplicht.
- **Gewijzigde ADR's:**
  - ADR-0007 (LC200-modulair): de daisy zit dan op de controller;
  - ADR-0002 (isolatie): de barrière zit op de controllerprint.
  Beide pas bijwerken na het besluit.
- Hoogte, koperdikte van de vermogensprint (1 oz volstaat volgens HW-007; 2 oz optioneel) en de connectorkeuze moeten
  vóór implementatie worden vastgelegd.

## Besluit Vincent (13-12-2026)
- Variant B; C vervalt. Design for Rework (HW-008) op beide prints, waar relevant. Autonome hardwarebeveiliging volledig
  op de vermogensprint.
- Binnenhoogte behuizing 70 mm; 10 mm extra tussen vermogens- en controllerprint; langere board-to-boardverbinding met
  mechanische afstandhouders; ruimte houden voor eventuele kleine FET-koellichamen (aan CHASSIS, TS-SAFE-12).
- Geforceerde luchtcirculatie met een ventilator in de behuizing (geen eigen ADR).
- TOLL-MOSFET's blijven. Geen nieuwe koelconstructies: eerst meten (O-35).
- 15 complete sets: 10 operationeel, 5 reserve/ontwikkeling, 2 daarvan voor kwalificatie.
- Geen bestelling of merge zonder Vincent.
- *Aanvulling 15-12 (HW-014, besluit Vincent 15-12):* na de proefpassing gaat de tussenruimte van 20 naar 10 mm (stack 52,5 mm) en
  komt er een reservering voor koelribben onder de FET's met een luchtkanaal onder de vermogensprint. De printverdeling
  verandert niet.
