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

**Waar de S2-comparator zit (P, vierde review):** op de meet-piggyback, dicht bij de LEM-aansluiting (korte analoge lijn).
De ADC voor de trend zit daar ook. LEK_OK is een eigen actief-hoge draad naar de interlock-AND op de MCB, **onafhankelijk
van busverkeer**; de systeembus meldt alleen waarden en gebeurtenissen.

**Synchronisatie over twee bussen (P):** één gedeeld gebeurtenisnummer per trigger, en het gemeten tijdverschil tussen
de LC200-bus en de systeembus (ADR-0003 A+C). Twee los verstuurde broadcasts bewijzen geen gelijktijdigheid. De
meetmodule meet, rekent en bewaart zelf een kort golfvormvenster rond de trigger; de MCB haalt resultaten, alarmen en
geselecteerde blokken op. Ruwe golfvormen over RS-485 sturen kan niet: 7 kanalen × 16 bit × 100 kS/s is al 14 Mbit/s
(`test_review4_examples`).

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
  - **Scopemassa (gecorrigeerd, vierde review, CA-64):** de IMD meet DUT ↔ het **zwevende CHASSIS**. Een geaarde scope
    verbindt de BNC-mantel met **PE**, en dat is een ander punt. Een lek DUT → mantel hoeft dus geen meetbaar pad naar
    CHASSIS te geven: de IMD ziet het niet vanzelf. Een metalen BNC-bus die de kast raakt, kan CHASSIS juist
    onbedoeld aarden. Daarom:
    - **alle BNC's, ook de trigger, geïsoleerd in het paneel gemonteerd**;
    - in het schema mantel, USB, `SYS_GND`, PE en CHASSIS als aparte netten tekenen;
    - beproeven met en zonder scope en USB wat de IMD werkelijk ziet, inclusief een bekende lekweerstand naar de mantel,
      en de invloed van print B op de primaire meetkanalen meten (O-66). Geen nieuwe isolatiemonitor.

## 4. Spanningskanalen V1…V5 (U: minimaal 3–4, potentiaalvrij)

| Kanaal | Tussen | Functie |
|---|---|---|
| V1 | bron+ ↔ bron−, vóór de scheider | arm-check (DC, RMS, piek, polariteit) voordat je sluit |
| V2 | over het **pluspad**: zekering, houder, verbindingen en pluscontact | trend van het hele pluspad. Geen unieke diagnose: verwisselde bijdragen geven dezelfde ΔV/ΔI, en een open scheider of een kapotte zekering kunnen dezelfde V2 geven (vierde review, CA-65). Voor een profiel **per contact** (TS-CH11-10) twee Kelvin-punten op dat contact; de zekeringval gaat dan in de KVL-balans |
| V3 | over de scheider in de min | contactprofiel. **U: ontwerp tweepolig** (voorbereid op hogere spanningen); in het begin enkelpolig met een doorverbonden minrail, en dan meet V3 alleen de spanningsval over die verbinding |
| V4 | pool ↔ CHASSIS, omschakelbaar + / − | isolatie: **V4 met een schakelbare bekende weerstand ís de IMD** (TS-SAFE-02) |
| V5 | bank+ ↔ bank−, na de scheider | is de bankzijde spanningsloos vóór het patchen? Controle V1 − V2 − V3 ≈ V5 |

**Potentiaalvrij per kanaal (P):** één gedeelde meetmassa zou bij V4 de meetkring zelf met CHASSIS verbinden, en dan
meet de isolatietest het eigen circuit. Met losse kanalen kan dat niet. Een verkeerde aansluiting geeft geen kortsluiting,
en de kanalen blijven bruikbaar bij de uitbreiding naar 60 V.

**Scheider (U):** mechanisch en elektrisch ontwerpen voor een tweepolige uitvoering (ruimte, aftakpunten, V3). Een
enkelpolige start is toegestaan.

**Stand van de scheider:** ~0 V erover en geen stroom is géén bewijs van "dicht". Een open scheider met de bankzijde op
dezelfde potentiaal (geladen C, HiCap) geeft hetzelfde. `contact_state` geeft dan nu "twijfel"; "dicht" vraagt een
gedefinieerde meetstroom. Voor de stand gebruikt de MCB het hulpcontact plus die meetconditie.

## 5. RLC-cellen (U, Vincent 17-12)

- 1–2 van de ~15 bestelde LC200's krijgen een spoel of condensator op de weerstandsaansluitingen (J103–J106). Via het
  patchpaneel kan dat element in serie of parallel. Doel: schakel- en blindstroomgedrag **veroorzaken of beheersen**,
  bijv. de inductie van de gewikkelde weerstanden compenseren bij de schakelfrequentie van een geschakelde voeding.
- **Geen wijziging aan LC200 RC2.** Plaats bij het RLC-aansluitpunt (D-13), niet op het koellichaam.
- **MCB:** een **derde kabelarm C** (de twee 1-in-5-splitters zijn vol), met een eigen heartbeatbuffer. In de registry de
  rol RES/CAP/IND. **Alles wat voor twee armen of tien modules gold, geldt nu voor alle fysieke armen en elke module die
  heartbeat kan krijgen** (vierde review, CA-62):
  - HC-1: uitval op welke arm ook → test afbreken, **alle drie** de heartbeats stoppen;
  - herstel pas na een verse uitbevestiging van **iedere bereikbare module**, ook een RLC-cel buiten het profiel; een arm
    die ontbreekt of onbekend is blijft uit; de verwachte armen komen uit de MCB-configuratie, niet uit discovery
    (`heartbeat_restore_allowed`, CA-69);
  - testen met 0, 1 en 2 extra nodes, uitval op iedere arm, wegvallen van de meetmodule, IMD_OK, LEK_OK en STOP, met
    controle van alle fysieke heartbeatuitgangen.
- **RS-485 op arm C (vierde review, CA-64, NEEDS-MEASUREMENT):** een derde heartbeatbuffer lost het aftakpunt van de
  datalijnen niet op. Met een derde afsluiting van 120 Ω zakt de rustspanning van 236 naar 161 mV, onder de 200 mV van de
  SP3485 (`test_third_arm_breaks_the_failsafe_bias`). Opties (voorstel, keuze Vincent, O-67):
  1. **elke arm een eigen RS-485-segment vanaf de MCB** (drie drivers): elk segment afgesloten op de MCB en aan het verre
     eind, bias per segment op de MCB. Bijkomend voordeel: een kortsluiting op één arm legt de andere niet plat
     (SFMEA bevinding 3). Kost twee extra transceivers;
  2. arm C achter het verre eind van arm A of B doorlussen (één lineaire bus, afsluiting verhuist naar het nieuwe eind);
  3. een korte, onafgesloten aftakking, alleen als de lengte tegen de flanktijd en met verkeer op de echte kabel is
     getoetst.

  Advies Claude: optie 1. Het blijft dezelfde LC200-interface.
- **Bescherming zonder LC200-wijziging:**
  - spoel: een eigen clamp over de spoel (bidirectionele TVS of RC-snubber), zodat ½LI² niet in de cel-TVS gaat
    (TS-RLC-03);
  - **condensator (gecorrigeerd, vierde review, CA-63):** alleen de volgorde is geen bewijs. Een afgeschakelde C kan
    geladen blijven terwijl V5 nul aangeeft; na een reset of handmatige patch kent de MCB beginspanning en polariteit
    niet. De regel:
    - de LC200 van de CAP-cel meet zelf V_A, V_DA en V_B. V_C = V_A − V_DA, en de spanning over het pad dat hij gaat
      sluiten is V_DA − V_B;
    - het profiel toont per toegestane patch een **begrensd pad** aan (bijv. in serie met een weerstandscel);
    - vlak vóór het sluiten: gemeten stap / padweerstand ≤ toegestane stroom. Geen geldige meting → CAP geblokkeerd
      (`cap_close_allowed`; padweerstand en stroomgrens uit het profiel eindig en positief, CA-70);
    - een **passieve ontlaadweerstand** vast over elke C, ook na STOP of AUX-uitval, zonder software
      (`bleed_time`); patchen pas als V_C gemeten onder de veilige grens is. ADR-0013 rekende op een MSP-pad en geldt
      hier niet.
- **Maskers en R3 (vierde review, CA-62):** de 22 maskers van de topologietest blijven bij de **tien RES-posities**.
  Een generieke all-on, een topologiemasker of R3 ("alle gezonde cellen aan") schakelt **nooit** een CAP- of IND-cel mee;
  alleen een profiel dat die cel expliciet noemt (`command_mask`).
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
| **Vergrendelende STOP** in de hardware-interlock van **alle drie** de armen, voorrang boven R3; ontgrendelen start niets; de DC-scheider blijft nodig voor een geleidend foutpad | MCB | P (advies ChatGPT: meenemen) |
| **BNC-trigger** op de MCB, ook zonder print B; tijdstip = commandomarker, verschil met de echte S1-flank meten; geïsoleerd in het paneel | MCB | P |
| **Geïsoleerde NTC's** op de middenaansluitingen en bij de scheider: lokaliseren van een slechte verbinding, ook als V2 het hele pluspad omvat | vermogensprint | P |
| **Indicatie bankspanning** op V5, beide polariteiten en AC, zonder firmware. Donker is **geen** vrijgave om te patchen en zegt niets over een losgeschakelde C | vermogensprint | P |
| MSP-aansluiting | MCB | P (D-01) |
| Koppeling RD6006 | MCB | P (N-2) |
| Fancontroller | gekocht | U |

## 8. Open
- **O-65** meetband: voorstel 10 kHz gekalibreerd, 100 kHz ontwerpdoel snelle analoge paden (HW-018 §2).
- **Systeembus RS-485 #2**: advies ChatGPT akkoord; akkoord Vincent?
- **O-67** RS-485-topologie met arm C (opties §5).
- **O-66** scope-piggyback: kanalen, schaal, bandbreedte, lek en koppelcapaciteit van de barrière.
- **A2-06 (AUDIT-002):** de enkelpolige start (vaste minbrug) krijgt een eigen IMD-schema. `contact_state` "dicht"
  vraagt een begrensde toetsfase met bekende stroom: bij 5 V/3 A levert 1P10S maar 0,821 A, onder `I_STATE_MIN`, en bij
  10P1S all-on blijft 0,183 V aan de ingang. Hulpcontact, elektrisch gesloten en overgangsweerstand zijn drie aparte
  uitspraken; na een bronwissel herhalen.
- **A2-08 (AUDIT-002), NEEDS-MEASUREMENT:** alleen al de passieve filters van de LC200 RC2 geven tussen lokale U en I
  0,19° bij 50 Hz, 3,77° bij 1 kHz en 33,13° bij 10 kHz ((1 MΩ ∥ 51 kΩ) × 220 pF tegenover 20 Ω × 10 nF). De lokale
  celmetingen dienen dus voor de balans (KCL/KVL), **niet** voor fase of Q. Fase en Q komen uit V1/S1 op de
  meet-piggyback, geijkt tegen een onafhankelijk fasepunt (TS-CH11-12). Gelijktijdig samplen haalt een analoog
  faseverschil niet weg.
