# ADR-0013 — Stroombegrensd precharge- en diagnosepad, apart ontlaadpad

Status: **Voorgesteld** (sync 13-12-2026). Model: `src/thunderstruck/precharge.py`.

## Besluit (voorstel)
1. **Plaats:** stroomafwaarts van de mechanische isolatieschakelaar, **parallel aan de MSP-aanvoertrap**, met een eigen
   schakelaar. Het pad kan de isolatieschakelaar dus **nooit** overbruggen.
2. **Functies:** kortsluitdetectie stroomafwaarts (spanningsdeler pad ↔ bank, `classify_downstream`), detectie van een
   ongewenst geleidende trap (samen met de MSP-diagnose, HW-003 §5), controle van de downstream-spanning,
   laadcurveanalyse (alleen bij toegevoegde C), precharge van FILTER/CAPACITIVE.
3. **De startmotorpuls wordt niet afgevlakt.** Na de diagnose sluit de MSP en daarna pas maken de cellen de laststap.
   Bij een gesloten trap voert het pad < 5 mA van 278 A (`test_precharge_does_not_shape…`).
4. **Apart ontlaadpad** voor toegevoegde C, ook als gedefinieerde last voor de MSP-diagnose.

## Dimensionering (47 Ω / 10 W is uitsluitend een DC-rekenvoorbeeld)

| | 16 V DC | 230 V AC (aparte variant) |
|---|---|---|
| Stroom bij kortsluiting stroomafwaarts | 0,34 A | 4,9 A |
| Vermogen in het pad, permanent | 5,4 W (binnen het voorbeeld van 10 W) | **1 126 W** |
| Minimale R voor 10 W permanent | 25,6 Ω | 5 290 Ω |

- Bij precharge van C wordt ½CV² in de weerstand gedissipeerd, onafhankelijk van R. Bij 10 mF en 16 V is dat 1,28 J. De **pulsenergie-rating** van het gekozen part is bepalend [V].
- Bij de 230 V-variant zijn spanningsvastheid, kruipwegen en pulsenergie de leidende eisen, niet de DC-stroom.

## Grens van de functie
Het pad vervangt de topologieverificatie (ADR-0010, RD6006) **niet**. In 10P1S geeft één ontbrekende cel 2,2 mV verschil,
onder de resolutie (`test_precharge_cannot_resolve…`). Zie C-08.
