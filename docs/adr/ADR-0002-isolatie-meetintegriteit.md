# ADR-0002 — Galvanische isolatie en meetintegriteit

Status: **Aanvaard** (gebruikersbesluit 09-12-2026).

> Galvanic isolation, measurement integrity and deterministic fault protection are architectural
> requirements, not optional features. Cheap Cheap mag. Dirty Ground niet.

## Besluit

### Voeding
- **Eén geïsoleerde DC/DC per cel**: AUX 24 V → 12 V, 1 W, ongeregeld (B2412S-klasse, besluit O-13; B1212S als alternatieve BOM-configuratie; pin-compatibele parts van andere fabrikanten; echte Mornsun-converters zijn niet leverbaar bij LCSC, zie `docs/components/research-2026-12-09.md` en ADR-0007 §5; 5 V vervallen).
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

## Gemeenschappelijk koellichaam en CHASSIS (aanvulling 09-12-2026, AUDIT-001 #3)
Elektrisch isoleren van de weerstanden op het koellichaam is thermisch contraproductief en wordt **niet** gedaan:
de aluminium behuizingen gaan rechtstreeks op het koellichaam. De interne isolatie tussen wikkeling en behuizing
is daarmee een common-cause-pad voor alle tien modules. Strategie: **detecteren, afschakelen, vergrendelen**
(TS-SAFE-*), onderbouwd met de Single Fault Analysis (`docs/safety/SFA-001.md`). **Besluit 09-12-2026 (O-24): CHASSIS is zwevend (niet aan PE) en wordt
bewaakt** door de isolatiebewaking (TS-SAFE-02). De SFA laat zien dat dit in alle topologieën enkelfoutveilig is.
Een externe verbinding van het chassis met aarde (scoopklem, behuizing tegen PE) ziet de isolatiebewaking vóór
het armen (TS-SAFE-03).

## Barrière in LC200 RC2 (aanvulling 16-12-2026, ADR-0015)
Met de printverdeling (ADR-0015) ligt de barrière SYS ↔ cel volledig op de **controllerprint**:
- de barrièrezone is 4 mm breed;
- alleen U301 (CA-IS3742LN) en PS401 (B2412S-1WR3) overbruggen haar (HW-010 §9).

De vermogensprint bevat geen SYS-domein meer: één celdomein plus CHASSIS-montage (`test_power_board_has_no_sys_domain`).
De massanetten blijven zoals hierboven. Er is geen generiek GND (ERC 0/0 op beide RC2-schema's).
