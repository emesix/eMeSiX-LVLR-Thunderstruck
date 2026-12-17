# HW-019 — Hardwarearchitectuur van de modules rond de hoofdcontroller (17-12-2026)

**Status: VOORSTEL**, met de besluiten van Vincent van 17-12 gemarkeerd als **U**. Vervangt de printindeling van
HW-017 §2 (MCB + "CH11-print"); de functies uit HW-017 §7.1 en HW-018 blijven gelden. Labels: **U** besluit Vincent,
**P** voorstel Claude, **O** open.

## 1. Principes

- **U · Vermogensprint onder, gevoelige elektronica erboven** (de les van de LC200: vermogensprint + controllerprint).
  Geen ene print waar alles op zit.
- **U · Functies in eigen modules die met de hoofdcontroller communiceren.** Bij een defect of een ontwerpfout kan een
  module worden uitgeschakeld zonder de rest.
- **U · Niet alles zelf ontwikkelen.** Een goedkopere commerciële module (bijv. AliExpress of Amazon) heeft de voorkeur,
  zoals voor de fancontroller.
- **U · Dimensioneren naar het koellichaam** (77–100 W): busbars, scheider en kabels op ~42 A RMS plus korte pulsen
  (HW-018 §5).

## 2. Modules

| Module | Functies | Bouw |
|---|---|---|
| **Hoofdcontroller (MCB)**, `SYS_GND` | LC200-bus (master), **drie** kabelarmen met elk een heartbeatbuffer achter de interlock-AND, systeembus (master), USB-UI, zoemer, 24 V-verdeling met een schakelbare zekering per module, noodstopingang, BNC-trigger | eigen print (JLCPCB) |
| **Vermogenspadmodule** | alle metingen op DUT-potentiaal: stroom S1, verschilstroom S2, spanningen V1…V5, IMD, scheiderbewaking, scopeuitgangen | vermogensprint + piggybacks (§3) |
| **Fancontroller** | PWM op temperatuur | **kant-en-klaar** gekocht; hoogstens een tacho-ingang op de MCB |
| **RLC-cellen** | 1–2 LC200's met een spoel of condensator in plaats van de weerstanden (§5) | bestaande LC200 RC2, ongewijzigd |
| **LC200 × 10** | weerstandsbank | bevroren (RC2) |

**Systeembus (P):** een tweede RS-485 tussen de MCB en de modules, los van de LC200-bus (lage zendduty van de LC200's
blijft intact), met dezelfde protocolsoftware. **Defecten:** de MCB kan elke module spanningsloos maken en weigert dan de
profielen die die functie nodig hebben. IMD_OK en LEK_OK gaan daarnaast als **hardwaresignaal** naar de interlock: valt
de vermogenspadmodule uit, dan valt de interlock af.

## 3. Vermogenspadmodule: vermogensprint met piggybacks

```
            BNC × n (scope, geaard)                 systeembus + IMD_OK/LEK_OK naar de MCB
                  ▲                                            ▲
   ┌──────────────┴──────────────┐          ┌─────────────────┴─────────────────┐
   │ B  scope-piggyback (optie)  │          │ A  meet-piggyback (altijd)        │
   │ geïsoleerde versterkers     │          │ V1…V5 potentiaalvrij, S1/S2-      │
   │ → BNC t.o.v. scopeaarde     │          │ ingangen, IMD-schakeling, ADC     │
   └──────────────┬──────────────┘          │ (simultaan), MCU, geïsoleerde bus │
                  │ zelfde aftaksignalen     └─────────────────┬─────────────────┘
   ┌──────────────┴────────────────────────────────────────────┴─────────────────┐
   │ vermogensprint: shunt (als S1 een shunt wordt), Kelvin-aftakkingen naar bron±,    │
   │ beide scheiderpolen vóór en na, bank±, CHASSIS; delers en IMD-brugweerstanden;   │
   │ LEM-aansluitingen; bevestiging aan de busbars                                    │
   └────────────────────────────────────────────────────────────────────────────┘
```

- **Vermogensprint (U):** draagt alleen wat stroom of spanning moet hebben: shunt, aftakpunten, delers en
  brugweerstanden, connectoren. Robuust, weinig onderdelen.
- **Meet-piggyback A (P):** de gevoelige elektronica voor het systeem. Los te vervangen.
- **Scope-piggyback B (U):** **geïsoleerde aftakpunten naar BNC.** Een scope is via zijn netsnoer geaard. Meten met
  een geaarde scope op het zwevende systeem maakt zelf een aardfout, en bij een tweede fout is de scope kapot. Met
  geïsoleerde versterkers ligt de BNC-mantel aan scopeaarde en blijft het systeem zwevend. **Optioneel:** alleen plaatsen
  als het nodig is.
  - Voorstel voor de kanalen (P): stroom (S1), V1 ingang, V2 spanningsval pluspool, verschilstroom (S2). De trigger
    komt van de MCB.
  - Vaste, opgedrukte schaal (bijv. "1 V = 100 A", waarde volgt uit de keuze).
  - De barrière van B hoort bij de isolatie die de IMD bewaakt. Lek- en koppelcapaciteit meten (O-66).

## 4. Spanningskanalen V1…V5 (U: minimaal 3–4, potentiaalvrij)

| Kanaal | Tussen | Functie |
|---|---|---|
| V1 | bron+ ↔ bron−, vóór de scheider | arm-check (DC, RMS, piek, polariteit) voordat je sluit |
| V2 | over zekering + scheider in de plus | contactprofiel; doorgebrande zekering = volle spanning |
| V3 | over de scheider in de min | contactprofiel. **U: ontwerp tweepolig** (voorbereid op hogere spanningen); in het begin enkelpolig met een doorverbonden minrail, en dan meet V3 die verbinding |
| V4 | pool ↔ CHASSIS, omschakelbaar + / − | isolatie: **V4 met een schakelbare bekende weerstand ís de IMD** (TS-SAFE-02) |
| V5 | bank+ ↔ bank−, na de scheider | is de bankzijde spanningsloos vóór het patchen? Controle V1 − V2 − V3 ≈ V5 |

**Potentiaalvrij per kanaal (P):** één gedeelde meetmassa zou bij V4 de meetkring zelf met CHASSIS verbinden, en dan
meet de isolatietest het eigen circuit. Met losse kanalen kan dat niet. Een verkeerde aansluiting geeft geen kortsluiting,
en de kanalen blijven bruikbaar bij de uitbreiding naar 60 V.

**Scheider (U):** mechanisch en elektrisch ontwerpen voor een tweepolige uitvoering (ruimte, aftakpunten, V3). Een
enkelpolige start is toegestaan.

## 5. RLC-cellen (U, Vincent 17-12)

- 1–2 van de ~15 bestelde LC200's krijgen een spoel of condensator op de weerstandsaansluitingen (J103–J106). Via het
  patchpaneel kan dat element in serie of parallel. Doel: schakel- en blindstroomgedrag **veroorzaken of beheersen**,
  bijv. de inductie van de gewikkelde weerstanden compenseren bij de schakelfrequentie van een geschakelde voeding.
- **Geen wijziging aan LC200 RC2.** Plaats bij het RLC-aansluitpunt (D-13), niet op het koellichaam.
- **MCB:** een **derde kabelarm** (de twee 1-in-5-splitters zijn vol), met een eigen heartbeatbuffer. In de registry de
  rol RES/CAP/IND.
- **Bescherming zonder LC200-wijziging:**
  - spoel: een eigen clamp over de spoel (bidirectionele TVS of RC-snubber), zodat ½LI² niet in de cel-TVS gaat
    (TS-RLC-03);
  - condensator: nooit rechtstreeks over de bron inschakelen. Eerst in serie met een weerstandscel of voorladen; dat is
    een volgorderegel in de MCB.
- **Telling:** bij 15 → 2 kwalificatie → 13 blijft na 10 bank + 2 RLC **1 reserve** over (bestelbesluit Vincent).

## 6. Meten in kHz (U: blindstroom in kHz, geschakelde voedingen)

- Bij kHz bepaalt de eigen inductie van een strip-shunt de fase (HW-018 §2: 2 nH / 50 µΩ → 14° bij 1 kHz). **S1 wordt
  daarom vrijwel zeker een LEM** of een laag-inductieve coaxiale shunt met correctie.
- U en I **gelijktijdig** samplen, ruim boven de hoogste frequentie. Ook V1…V5 en de scopeversterkers krijgen die
  bandbreedte.
- Uit de golfvorm (software): P, S, Q₁ (fundamenteel), vervormingsvermogen D, THD, DC-deel, harmonischen.
- **Enkelzijdige gelijkrichting:** een DC-deel plus harmonischen. De inductie van de weerstanden laat de stroom naijlen,
  zodat de diode langer dan een halve periode geleidt; bij het afschakelen rinkelt het. De meting houdt verschuiving (Q₁)
  en vervorming (D) uit elkaar. De inductie zelf meten volgens TS-EMC-01/04.
- **Hoogste frequentie: open (O-65)**, 10 kHz of 100 kHz. Dat bepaalt de ADC, de sensor en de isolatieversterkers.

## 7. Hardware-checklist

| Item | Waar | St |
|---|---|---|
| LEM S2 (verschilstroom) + 3D-mal | busbars, vermogenspadmodule | U (type O-62/O-64) |
| S1 hoofdstroom (LEM of shunt) | vermogenspadmodule | O (O-63, O-65) |
| V1…V5 potentiaalvrij | meet-piggyback | U |
| IMD (V4 + schakelbare brug) + zelftest | meet-piggyback + vermogensprint | U |
| Scope-BNC geïsoleerd | scope-piggyback | U |
| Tweepolige scheider, hulpcontactingang | mechaniek, MCB | U |
| Derde kabelarm | MCB | U (volgt uit §5) |
| Noodstop in de interlockketen | MCB | P |
| BNC-trigger bij de start van een puls | MCB | P |
| NTC op middenaansluiting en scheider | vermogensprint | P |
| Lampje "bankzijde onder spanning" (uit V5-aftakking, zonder software) | vermogensprint | P |
| MSP-aansluiting | MCB | P (D-01) |
| Koppeling RD6006 | MCB | P (N-2) |
| Fancontroller | gekocht | U |

## 8. Open
- **O-65** hoogste meetfrequentie (10 of 100 kHz).
- **Systeembus RS-485 #2**: akkoord Vincent?
- **O-66** scope-piggyback: kanalen, schaal, bandbreedte, lek en koppelcapaciteit van de barrière.
