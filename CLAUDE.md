# Projectinstructies — eMeSiX-LVLR Thunderstruck

- Werk alleen in deze repo. `eMeSiX-Bike` alleen aanpassen voor verwijzingen naar dit project, en alleen op verzoek.
- Taal: documentatie in het Nederlands, code en identifiers in het Engels. Linux-first. Python met uv, pytest en ruff.
- Verzin geen datasheetwaarden, pinouts, LCSC-nummers, prijzen of testresultaten. Elke parameter in `params.py` krijgt een tag: REQ, ASSUME of VERIFY. Een VERIFY-waarde mag pas in een ontwerpbeslissing worden gebruikt als de datasheet is gecontroleerd. Zet de bron dan in de docs.
- Elke rekenclaim in de docs heeft een test. Een nieuwe requirement krijgt een test, of een notitie waarom die er nog niet is.
- Geen claims over compliance of productierijpheid. Geen bestelling of productieorder zonder expliciete opdracht.
- KiCad: **nooit een generiek GND-symbool**. Massanetten zijn `SYS_GND`, `ISO_GND_xx`, `ISO_AGND`, `ISO_DGND`, `ISO_DRV_GND`, `SHUNT_KP/KN` en `CHASSIS` (ADR-0002). Verschillende cellen worden nooit galvanisch met elkaar verbonden.
- Ontwerpvolgorde: ADR → requirements → rekenmodule + tests → componentselectie (datasheet en LCSC-voorraad gecontroleerd) → KiCad-schematic → review → layout → 2 prototypes → kwalificatie → batch.
