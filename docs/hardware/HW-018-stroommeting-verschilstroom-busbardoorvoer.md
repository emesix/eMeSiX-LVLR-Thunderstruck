# HW-018 — Stroommeting, verschilstroom en busbardoorvoer: onderzoek (17-12-2026)

**Status: ONDERZOEK.** Niets gekozen. Opdracht Vincent (17-12): dit is het deel van het project waar we nu zijn. De
busbars liggen nog niet vast, dus er is nog geen sensortype. Rekenwerk: `main_controller.py`,
`tests/test_main_controller.py`. Hoort bij HW-017 §7.1.

## 1. Wat er gemeten moet worden

| Sensor | Doel | Stand |
|---|---|---|
| **S1: hoofdstroom** (CH11, TS-SYS-03) | DUT-stroom ±400 A piek, DC én AC; **blindstroom in AC zien**; ook de 3 A van de topologietest (TS-VER-07) | shunt of LEM: **uitzoeken** (§2) |
| **S2: verschilstroom** | zo laag mogelijke DC + AC verschilstroom, beide busbars door één sensor | **LEM** (Vincent): met shunts kan dit niet (§3) |

Interpretatie van Claude: "twee LEM-sensoren" = S1 en S2. S1 kan ook een shunt worden. Graag corrigeren als het anders
bedoeld is.

## 2. Blindstroom: shunt of LEM?

Blindstroom (en blindvermogen Q) is **fase** tussen U en I. De weerstandsbank is ohms, dus de echte Q is klein ten
opzichte van P. Elke fasefout in de meetketen verschijnt als schijn-Q: ongeveer `S · sin(Δφ)`
(`test_phase_error_turns_into_false_reactive_power`). Bij 16 V RMS en 280 A (4,5 kVA) is 1° al 78 var.

Drie bronnen van fasefout, elk met een eigen test:

| Bron | Formule | Voorbeeld (waarden ASSUME, per onderdeel VERIFY) |
|---|---|---|
| eigen inductie van de shunt | atan(ωL/R) | 2 nH over 50 µΩ: **0,72° bij 50 Hz, 14° bij 1 kHz** (`test_low_ohm_shunt_inductance_dominates_the_phase`) |
| bandbreedte van een LEM | atan(f/f_bw) | 50 kHz bandbreedte: 0,06° bij 50 Hz (ondergrens; kern en elektronica komen erbij) |
| tijdverschil tussen U- en I-sample | 360°·f·Δt | 10 µs: 0,18° bij 50 Hz |

**Wat dat betekent:**
- **Shunt:** goed voor DC (geen offsetdrift door magnetisme, bekende nulpunt, en de 3 A van de topologietest is
  haalbaar met een goede versterker). Voor AC bepaalt de **eigen inductie** de fase, en die groeit met de frequentie.
  Een gewone strip-shunt van 50–100 µΩ is daarom voor blindstroom niet vanzelf beter. Een coaxiale of laag-inductieve
  shunt, of een softwarecorrectie met de gemeten L/R-tijdconstante, kan dit oplossen.
- **LEM (closed-loop Hall of fluxgate):** kleine fase bij netfrequentie, galvanisch gescheiden. Voor DC wel offset en
  drift, en 40 mA (σ topologietest) uit een ±400 A-sensor is 10⁻⁴ van het bereik (`test_ch11_dynamic_range_is_80_db`).
  Voor de topologietest dan dus het lage bereik apart (N-2: de RD6006-uitlezing, O-56).
- **Hoe dan ook:** U en I **gelijktijdig** samplen (simultane ADC of een vaste, gecorrigeerde vertraging). Anders bepaalt
  het tijdverschil de fase, niet de sensor.

**Meetband (O-65, advies ChatGPT, voorstel):**
- **10 kHz gekalibreerd** voor startmotorbelasting, blindvermogen en harmonischen; V1 en S1 als gelijktijdig paar voor het
  bronvermogen, V5 voor de bankzijde. Bij THD de gebruikte band en orde rapporteren (bij 1 kHz past de tiende harmonische
  in 10 kHz, bij 10 kHz alleen de grondgolf). Een anti-aliasfilter vóór elke ADC.
- **100 kHz als ontwerpdoel** voor de snelle analoge paden (S1, V1, V5, de scope-piggyback) en voor karakterisering volgens
  TS-EMC-04. Wie compensatie boven 10 kHz kwantitatief wil beoordelen, moet het U/I-paar daar op gain en fase controleren.
  De scope haalt verloren bandbreedte in S1 niet terug.
- Fasezuiverheid (NEEDS-MEASUREMENT): 1° is 278 ns bij 10 kHz en 27,8 ns bij 100 kHz (`test_review4_examples`).
- V4/IMD, temperatuur en het S2-interlockpad houden hun eigen, lagere meetfrequentie en responstijd.

**Nog uitzoeken (O-63):**
1. Welk frequentiebereik: alleen netfrequentie, of ook dynamo/rimpel tot in de kHz? Bij kHz wint de LEM duidelijk.
2. Shunt-L van concrete kandidaten (datasheet of meting met de RLC-meter/scoop), LEM-fase van concrete kandidaten.
3. **Kalibratie (gecorrigeerd, vierde review PR #4, CA-66):** de eerdere tekst wilde de fase op nul zetten op de eigen
   weerstandsbank, "want die is ohms". Daarmee kalibreer je precies de zelfinductie weg die we willen zien en
   compenseren (HW-019 §5–6). Wel: een **onafhankelijke bekende fase** (een niet-inductieve referentie, of de apart
   gekarakteriseerde Z(f) van dezelfde patch volgens TS-EMC-01/04), en de **relatieve fase van beide volledige ketens**
   (U en I, inclusief isolatie, filters en ADC) meten. Een opgegeven −3 dB-bandbreedte legt de fase niet uniek vast; het
   eerste-ordemodel in de tabel is een voorbeeld.
4. Of de RLC-modi (ADR-0014, CAPACITIVE/INDUCTIVE) de blindstroom moeten verifiëren: dan is de meting meteen de proef van
   die modi.

## 3. Verschilstroom: één LEM om beide busbars

- **Type:** DC + AC (type B), dus fluxgate. Een gewone Hall-sensor heeft een offset die groter is dan de mA's die we
  zoeken. Kandidaten pas kiezen als de busbardoorsnede bekend is (§4).
- **Zo laag mogelijk:** de ondergrens komt niet alleen van de sensor maar ook van de **onderdrukking van de grote
  stroom**. Bij mA naast 280 A per geleider is een relatieve fout van ≤ 2,1·10⁻⁵ nodig (93 dB,
  `test_mA_residual_at_full_current_needs_single_core_summation`). Wat dat in de praktijk beperkt: de **positie van de
  geleiders in de kern** (asymmetrie geeft schijnverschil en kan de kern lokaal verzadigen) en externe velden van
  bochten en de rest van de bank.
- **Daarom is de mal ook een meetonderdeel:** hij houdt beide busbars symmetrisch en altijd op dezelfde plek in de kern.
  Herhaalbaar centreren is wat de onderdrukking haalbaar maakt.
- **Plaats:** op een recht stuk tussen de scheider en de eerste aftakking (HW-017 §6.1), weg van bochten en de
  hoofdlus.
- **Grenzen:** een waarschuwing (trend) en een afschakelgrens (comparator in de interlock op de MCB, TS-MCB-16).
  Waarden volgen uit het gekozen type en een meting op de opstelling met en zonder stroom (de nulverschuiving bij 280 A
  is de echte ondergrens).
- **Samen met de IMD:** de eerste fout in het zwevende systeem ziet de IMD, de stroom ziet de LEM (HW-017 §7.1).

## 4. 3D-geprinte mal: doorvoer en isolatie tussen de busbars

De mal heeft drie functies: busbars **mechanisch vasthouden**, **symmetrisch centreren** in de LEM (§3), en de
**isolatie tussen DUT+ en DUT−** waar ze vlak naast elkaar door de kern gaan.

Uitzoeken (O-64):
- **Maat:** opening van de LEM tegen twee busbars plus wanden. Dit koppelt de keuze van busbar en LEM. Opties:
  1. busbars direct door een sensor met een grote opening;
  2. ter plaatse overgaan op twee ronde geleiders (kabel of staaf) door een kleinere opening;
  3. twee platte bars gestapeld met een geprinte tussenwand.
- **Isolatie:** in rev. A is het verschil tussen de bars ≤ 22,6 V piek (TS-SAFE-10). Ontwerp de wanddikte en de
  kruip- en luchtwegen meteen voor de toekomstige ELV-uitbreiding tot 60 V (`docs/scope.md`), zodat de mal dan niet
  opnieuw hoeft. De isolatie mag ook niet bezwijken als een busbar warm wordt.
- **Materiaal:** de busbars worden warm bij de pulsen en bij een slecht contact (de scheider ernaast, HW-017 §7.1). PLA
  verweekt al bij lage temperatuur. PETG, ASA, PC of PA zijn kandidaten; de keuze volgt uit de gemeten
  busbartemperatuur. Geen aanname van brandklasse zonder materiaalgegevens.
- **Vast en herhaalbaar:** de mal klemt de bars en de LEM in één vaste positie (repareerbaar: los te nemen zonder de
  positie te verliezen, bijvoorbeeld met paspennen).
- **Controle:** isolatieweerstand bar ↔ bar en bar ↔ CHASSIS meten met de IMD-brug en een isolatietester; de
  nulverschuiving van de LEM meten met stroom door beide bars.

## 5. Busbars: dimensioneren naar het koellichaam (Vincent 17-12)

**Uitgangspunt:** het koelvermogen is 77–100 W (met ventilator). Hoge stromen zijn dus altijd korte pulsen; de startpuls
begint rond 200 A (222 A bij 14,4 V, HW-001 §5) en zakt snel naar ~60 A. Lang duren kan alleen binnen de koeling. Een
busbar voor 280 A continu is dus overdadig. Doel: µΩ, geen mΩ, met een goede kosten-batenverhouding.

**De som** (`test_cooling_limits_the_long_term_bank_current`, `test_busbar_half_stays_in_micro_ohms`,
`test_25_mm2_is_enough_for_pulse_and_continuous`):
- **Continue stroom volgt uit de koeling:** I_rms = √(P_koel / R_bank). In 10P1S (0,0572 Ω, de laagste) is dat
  **36,7 A bij 77 W en 41,8 A bij 100 W**. Andere configuraties hebben een hogere R en dus minder stroom. De busbar heeft
  een thermische tijdconstante van minuten en ziet dus deze RMS-waarde, niet de piek.
- **Puls, adiabatisch (geen koeling tijdens de puls, dus conservatief), 25 mm² koper:**
  - 222 A, 10 s vol aangehouden: +3,9 K;
  - het slechtste geval van 279,8 A gedurende 10 s, tot de firmware of de NTC stopt: +6,3 K.
- **Continu:** 41,8 A in een hele bar van 0,3 m van 25 mm² geeft 0,36 W. Dat is niets.
- **Weerstand per railhelft** (0,15 m, het koellichaam is ~300 mm, middenvoeding): **16 mm² 162 µΩ, 25 mm² 103 µΩ,
  48 mm² (12 × 4) 54 µΩ.** Allemaal in de µΩ.
- **Stroomverdeling:** een verschil van ~100 µΩ tegen 0,6 Ω per cel is < 0,02 %. De rail heeft geen invloed op hoe de
  stroom over de modules verdeeld wordt.

**Conclusie:** **25 mm² koper-equivalent is ruim genoeg**; thermisch zou zelfs 16 mm² volstaan. Meer koper koopt alleen
nog µΩ die er niet toe doen. Neem daarom wat goedkoop en standaard te krijgen is: een degelijke **aardrail met
voorgeboorde gaten** van ≥ 25 mm² (een gangbare 12 × 4 mm-rail is 48 mm² en dus ruim). De voorgeboorde gaten zijn de
echte waarde: elke module zit met één schroef vast, los te nemen en te vervangen.

**Waar de µΩ wél zitten: de verbindingen.** Elke schroefverbinding (module-aftakking, middenaansluiting, scheider,
shunt) ligt in dezelfde orde als de hele railhelft (ASSUME, meten). Schone contactvlakken, het juiste aanhaalmoment en
borging zijn belangrijker dan de doorsnede. De MCB ziet een verslechterende verbinding als restterm in de balanscontrole
(T-14) en, bij de scheider, in de spanningsval (TS-CH11-10).

**RLC-bedrijf (vierde review, CA-67):** de 41,8 A RMS uit het koelvermogen geldt voor een **ohmse** last. Met blindstroom
kan de aanvoer meer stroom voeren zonder evenredige warmte in de weerstanden. Voorbeeld: 40 A door de bank (91,5 W) plus
20 A in kwadratuur geeft 44,7 A RMS in de aanvoer (`test_review4_examples`). Bij compensatie kan een tak juist veel
stroom voeren terwijl S1 klein blijft. Daarom begrenst het profiel de **werkelijke RMS- en piekstroom van S1 én van de
betrokken RLC-takken** (elk met de shunt van zijn eigen LC200). Een grotere rail is niet nodig: 25 mm² heeft bij die
stromen nog ruim marge.

**Hetzelfde principe geldt voor de rest van de keten** (voorstel, uitzoeken bij de componentkeuze):
- de scheider, kabels en shuntmontage dimensioneren op ~42 A RMS plus de pulsen, binnen de kortstondige rating van het
  type (VERIFY per onderdeel), niet op 280 A continu;
- de hoofdzekering blijft gekozen op het afschakelvermogen (ADR-0004). Dat staat los van de continue stroom.

## 6. Wat dit voor de printen betekent (voorlopig)

| Print | Gevolg |
|---|---|
| MCB | LEM-ingang voor S2: voeding van de sensor, comparator naar de interlock, ADC-kanaal. Als S1 een LEM wordt: ook die ingang (bij voorkeur simultaan met de U-meting) |
| CH11-print | U-meting en, als S1 een shunt wordt, de shuntversterker (simultaan met U); spanningsval per pool over de scheider (TS-CH11-10) |

De voeding en het uitgangstype van de LEM's liggen pas vast na de keuze. De MCB krijgt daarom een **generieke
sensoringang** (voeding selecteerbaar via soldeerbrug, analoge ingang met instelbare deler), zodat de print niet
wacht op de busbarkeuze. Dat is het voorstel om 16-01 te halen.

## 7. Functies uit de LC200-fase die nu bij de hoofdcontroller horen

Alles wat in de LC200-fase optioneel, uitgesteld of "systeemniveau" was en binnen de scope valt.

| Functie | Bron | Wat de MCB doet | Hardware nodig? |
|---|---|---|---|
| CH11 als referentie | TS-SYS-03, D-09 | CH11-print | ja (CH11-print) |
| Verschilstroom (RCM) | ADR-0012, TS-RCM-* (was optioneel) | LEM S2, comparator, trend | ja: LEM-ingang |
| Bewaking van de scheider | TS-ISW-02…05 (was MSP-route) | spanningsval per pool, stand open/dicht/twijfel, intermitterend contact (`intermittency_events`), optioneel een NTC per aansluiting | ja: 2 kanalen op de CH11-print; NTC-ingang optioneel |
| Hulpcontact scheider | D-06, TS-ISW-04 | ingang in de interlock; vastgelaste contacten herkennen | ja: één ingang |
| IMD met zelftest | TS-SAFE-02…04/09, freeze-criterium 2 | CH11-print | ja |
| Hardware-interlock voor alle modules | TS-SAFE-04, freeze-criterium 2 | AND vóór de heartbeats | ja (MCB) |
| Ventilator in de behuizing | ADR-0015 | sturen, tacho, zekering | ja: PWM + tacho-ingang |
| Levensloop per serienummer | TS-ID-10 (was "later") | bedrijfsuren, schakelcycli, max. temperatuur, cumulatieve energie per LC200 in de registry | nee, software + flash |
| Open weerstand, drift, NTC-asymmetrie | TS-THERM-02, HW-017 §7.1 | per module R = U/I en trend | nee |
| Contactweerstand van de patchkabels/bruggen | balanscontrole T-14 | KVL-restterm per pad als trend | nee |
| Regelmodi CC/CV/CP/CR, laagfrequente PDM, thermische load balancing | `docs/scope.md` secundair, TS-CAP-01 | profielen op de MCB, gesynchroniseerd via de broadcast-trigger | nee |
| Accucapaciteitstest | `docs/scope.md` secundair | Ah/Wh uit CH11, eindspanning, profiel | nee |
| Firmware-update van de modules over RS-485 | HANDOVER-MAIN-CONTROLLER §2.4 (optioneel) | bootloader via de bus (VERIFY AN2606) | nee |
| RLC-modi registreren en verifiëren | ADR-0014, T-17 | modus in het profiel; blindstroom als controle (§2) | nee (klem: D-13) |
| HiCap ontladen na de test | ADR-0013 (precharge/ontlaadpad) | met de cellen in een veilige stap ontladen tot een veilige spanning, dan melden | nee: via de bestaande cellen (te bevestigen) |
| Toedeledoekie-meldingen | TS-THERM-07, T-18 | UI | nee |

Niet overgenomen, omdat het in de LC200 zit en bevroren is: het fijne V_DS-pad (TS-DIAG-03, DNP) en de optionele NTC bij
de FET's. De MCB gebruikt ze als ze ooit geplaatst worden; er zijn geen eisen aan.

## 8. Vragen aan Vincent
1. Klopt de interpretatie S1 (hoofdstroom, shunt of LEM) + S2 (verschilstroom, LEM)?
2. Welk AC-frequentiebereik voor de blindstroom: alleen netfrequentie, of ook rimpel/dynamo in de kHz?
3. Mag de MCB een generieke sensoringang krijgen, zodat de print 16-01 haalt vóórdat busbars en LEM's gekozen zijn?
