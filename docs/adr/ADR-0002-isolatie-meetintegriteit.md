# ADR-0002 — Galvanische isolatie en meetintegriteit

Status: **Aanvaard** (gebruikersbesluit 09-12-2026).

> Galvanic isolation, measurement integrity and deterministic fault protection are architectural
> requirements, not optional features. Cheap Cheap mag. Dirty Ground niet.

## Besluit

### Voeding
- **Eén geïsoleerde DC/DC per cel**: 5 → 12 V, 1 W, ongeregeld (kandidaat: **Mornsun B0512S-1WR3** via LCSC voor de batch; een TZT-kloon van AliExpress is acceptabel voor prototypes). 12 V voor de gate drive, een low-noise LDO naar 3,3 V voor MCU, INA en ADC.
  - Ongeregeld: geef de converter een minimale belasting, anders loopt de uitgang op. De 15 V-zener aan de gate begrenst V_GS.
  - Ferriet + LC-filter vóór de analoge 3,3 V. Rimpel, koppelcapaciteit en CMTI meten tijdens de prototypetest (O-03).
- Nog niet twee converters per cel. Eén converter met goed gefilterde rails, eerst meten.
- **CH11 heeft een eigen geïsoleerd domein.**

### Massanetten (KiCad: nooit een generiek GND-symbool)
| Net | Functie |
|---|---|
| `SYS_GND` | centrale voeding en communicatie (primaire kant) |
| `ISO_GND_01…10` | zwevende referentie per cel (per cel een eigen netnaam in de hiërarchie) |
| `ISO_AGND` | INA, ADC en referentie |
| `ISO_DGND` | MCU en digitaal |
| `ISO_DRV_GND` | retour van de gate driver |
| `SHUNT_KP` / `SHUNT_KN` | Kelvin-meetaansluitingen; hier loopt geen vermogensstroom |
| `CHASSIS` | aluminium koellichaam, nooit een referentie |

Binnen één cel zijn de `ISO_*`-netten **niet** van elkaar gescheiden. Ze komen bij het referentiepunt samen
via expliciete **net ties**, met gecontroleerde retourpaden. Geen willekeurige onderbrekingen in het massavlak.

### Meetketen
- De shunt wordt uitsluitend **differentieel** gemeten (INA181A2, gain 50) via Kelvin-sporen, met een gematcht RC-ingangsfilter en anti-aliasing vóór de ADC.
- Een gebufferde, low-noise referentie op 1,65 V.
- De piekstroom van de gate driver krijgt een eigen lus (ontkoppeling direct aan driver en FETs, retour via `ISO_DRV_GND`). Die stroom loopt nooit door `ISO_AGND`.
- **De beveiliging gebruikt een eigen snel pad** vóór het anti-aliasfilter (ADR-0004). Een filter van 20 µs in het tripsignaal verdrievoudigt de piekstroom (`test_latency_converts_into_peak_current`).

### Thermiek zonder kortsluiting
Koperen vlakken aan de onderkant met thermische vias onder de FET-tabs, en een elektrisch isolerende thermal pad naar het koellichaam (`CHASSIS`). De spanning tussen cellen blijft laag (< 100 V); de isolatie- en kruipwegeisen zijn bescheiden.

## Verificatie
Een crosstalktest: een naburige cel schakelt 26 A terwijl de cel onder test stilstaat. De meetfout moet onder ~50 mA blijven (TS-MEAS-06).
