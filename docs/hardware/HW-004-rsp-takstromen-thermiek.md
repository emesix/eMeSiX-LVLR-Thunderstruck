# HW-004 — Resistor Switching PCB (RSP = LC200-schakelprint): takstromen, koper en FET-koeling (13-12-2026)

Interpretatie: **RSP = de LC200-schakelprint per cel** (ADR-0007/0009, HW-002). Zie conflict C-07 als iets anders bedoeld was.
Model: `src/thunderstruck/branch_currents.py`, tests: `tests/test_branch_currents.py`.

## 1. Wordt 263 A ergens op een cel toegepast?
**Nee.** De repo dimensioneert de cel al op haar eigen stroom (TS-LC-04, ADR-0007 §3, `switch_platform.check`). De
foutstromen in ADR-0004 (2,98 kA door een cel) zijn **foutgevallen** (weerstanden overbrugd), geen bedrijfsstroom; die
analyse blijft geldig. **Wel gevonden:** ADR-0007 §3 en TS-PWR-01 noemen "max. 26,7 A DC / 37,7 A piek". Dat is
**nominaal** (0,6 Ω). Met de gemarkeerde tolerantie (±5 %, "1.2ΩJ") en een koude switch is het maximum
**28,0 A DC / 39,6 A piek** (gecorrigeerd in beide documenten).

## 2. Maximale lokale stroom per configuratie (16 V DC; AC-piek × √2)

| nPmS | Per cel | Per weerstand | Busbar / MSP |
|---|---|---|---|
| 10P1S | 28,0 A | 14,0 A | 279,8 A (zonder MSP) |
| 5P2S | 14,0 A | 7,0 A | 69,9 A |
| 2P5S | 5,6 A | 2,8 A | 11,2 A |
| 1P10S | 2,8 A | 1,4 A | 2,8 A |

**Bewijs dat geen overgangstoestand dit overschrijdt** (`test_no_mask_or_transition…`): voor alle vier topologieën en
alle 1 024 schakelmaskers, bij 16 V en bij 22,6 V piek, blijft elke cel ≤ V/R_cel,min. Reden: elke cel heeft haar
eigen weerstanden in serie met haar eigen schakelaar.

**Serieschakelaars en overgangen.** In een string draagt elke cel dezelfde stroom. Staat er één cel uit, dan is de stroom
0 en staat **de volle stringspanning over de uitgeschakelde cel** (≤ 22,6 V, onder de TVS-stand-off van 26 V). Dat is een
spanningsbelasting, geen stroombelasting (`test_off_cell_in_a_string…`). Een patchfout die cellen in een string overbrugt,
zet hooguit de volle spanning over één cel; dat is dezelfde grens als 10P1S.

**Weerstand met open partner:** de celstroom halveert; de overgebleven weerstand blijft ≤ 14,0 A DC / 19,8 A piek.

## 3. Koperbanen (per cel, ~28 A RMS)

| Uitvoering | R (80 × 15 mm) | P bij 28 A | Breedte voor ΔT 20 K (IPC-2221, buitenlaag, oriënterend) |
|---|---|---|---|
| 1 oz (35 µm) | 2,62 mΩ | **2,05 W** (meer dan één FET) | 19,5 mm |
| 2 oz (70 µm) | 1,31 mΩ | 1,03 W | 9,8 mm |
| 2 oz, beide buitenlagen parallel | ~0,66 mΩ | ~0,5 W | — |
| Lokaal versterkt (koperstrip of busbar gesoldeerd op het pad) | geometrieafhankelijk | — | — |

- De IPC-2221-fit is conservatief voor brede sporen en houdt **geen rekening met de weerstanden van 100 W direct
  onder de print**. De echte temperatuur volgt uit een thermische simulatie en een IR-meting (TS-PLAT-05).
- Voorstel (niet besloten): **2 oz op beide buitenlagen** voor RES_LO/PWR_B; bij 1 oz verdubbelt het koperverlies.
  Lokale versterking met een gesoldeerde strip alleen als het prototype dat vraagt. Kostenverschil 1 oz ↔ 2 oz: offerte (O-07), niet geschat.

## 4. FET-koeling: opties (per FET 1,6 W bij 2 mΩ, 3,0 W bij het ontwerpdoel van 3,8 mΩ)

| Optie | Thermisch pad | Rekenwaarden [B]/[A] | Maakbaarheid | Isolatie naar CHASSIS |
|---|---|---|---|---|
| A. PCB-koper + thermische via's (HW-002 besluit 15) | FET → koper → via's → onderzijde → lucht | één via 0,3 mm ≈ 163 K/W; 50 via's ≈ 3,3 K/W; daarna convectie, onbekend [V] | standaard | n.v.t. (geen metaal), maar de print zit boven warme weerstanden |
| B. A + **DNP-thermische interface** naar het koellichaam (HDA2-01) | via's → onderzijde → isolerende pad → beugel/plaat → koellichaam | pad 0,3 mm, 2 W/mK, 1 cm² ≈ 1,5 K/W [A] | reservering in de layout, pas bestukken na meting | pad is barrière; beugel = CHASSIS (TS-SAFE-12) |
| C. Uitsparing in de PCB, FET direct op het koellichaam | FET-tab → isolatiefolie → koellichaam | dominant: folie + contact [V] | **past niet bij de gekozen TOLL/HSOF** (onderzijde gekoeld, gesoldeerd). Werkt alleen met TO-220/TO-247 of een bovenzijde-gekoeld pakket → andere FET | folie is barrière |
| D. Apart FET-profiel | als C | — | extra mechaniek | profiel = CHASSIS |

Voorstel: **B** (HDA2-01 aanvaard als reservering; C-12). Optie C is relevanter voor de MSP (HW-003 §7), waar de
FET-keuze nog open is.

**Isolatie FET ↔ koellichaam.** De drain van elke cel ligt op een eigen zwevend potentiaal. Elk metaal deel met
thermisch contact is CHASSIS (TS-SAFE-12). Een isolerende pad of folie hoort daarom bij de barrière cel ↔ CHASSIS en wordt
door de IMD bewaakt (SFA-001 knoop M/B).

## 5. GoodWe-koellichaam
Blijft primair voor de weerstanden (2,2 kg, HW-001). De FET-warmte van de cellen (10 × 2 × 1,6 W ≈ 32 W) is klein ten opzichte van
de weerstanden; de MSP-warmte (~77 W) hoort op een **eigen** koellichaam (ADR-0011).
