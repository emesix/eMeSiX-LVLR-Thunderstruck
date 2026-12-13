# HW-003 — Main Switching PCB: functionele architectuur (voorstel, 13-12-2026)

Status: **functioneel concept** bij ADR-0011 (voorgesteld). Geen schema, geen layout, geen componentkeuze. Alle
getallen zijn **[B]** (`src/thunderstruck/msp.py`, `tests/test_msp.py`) op **voorbeeldwaarden [A]**: N = 8
FET's per positie (IPT012N08N5-klasse, R_DS(on) warm ≈ 2 mΩ [V]), trip 450 A, latency 2 µs.

## 1. Keten en blokschema

```mermaid
flowchart LR
  SRC[DUT / bron] --> F[Hoofdzekering<br/>ADR-0004]
  F --> ISW[Isolatieschakelaar 2-polig<br/>galvanisch, stroomloos bediend<br/>Kelvin mV/HV + NTC]
  ISW --> FEED[Aanvoertrap<br/>a b back-to-back, N parallel<br/>domein ISO_GND_21]
  ISW --> PRE[Precharge/diagnose<br/>R + schakelaar]
  PRE --> BUSP
  FEED --> BUSP[Busbar +]
  BUSP --> CELLS[10 x LC200<br/>patchpaneel nPmS]
  CELLS --> BUSN[Busbar −]
  BUSP -.-> DIS[Ontlaadpad<br/>gedefinieerde last]
  DIS -.-> BUSN
  BUSN --> RET[Retourtrap<br/>a b + shunt tussen sources<br/>domein ISO_GND_22, CH11-functie]
  RET --> ISW
  RCM((Fluxgate-kern<br/>om beide busbars<br/>optioneel)) -.- BUSP
  RCM -.- BUSN
  IL[Hardware-interlock<br/>AND van ok-signalen] --> FEED
  IL --> RET
  IL --> HB[HEARTBEAT naar cellen]
```

ASCII (zonder renderer):
```
DUT+ ─ zekering ─ ISW pool 1 ─┬─[aanvoer a|b]─┬─ busbar+ ─ cellen ─ busbar− ─[retour a|shunt|b]─ ISW pool 2 ─ DUT−
                              └─[R_pre + S]───┘     └──[ontlaad R_dis + S]──┘
                         fluxgate-kern om busbar+ en busbar− samen (optioneel)
```

## 2. Stromen (dimensionering)

| Grootheid | Waarde | Opmerking |
|---|---|---|
| 10P1S, 16 V DC, nominaal | 263 A | de waarde uit de brief (C-05) |
| 10P1S, 16 V DC, worstcase | **278 A** | −5 % weerstanden, koude switches |
| 10P1S, 16 V RMS AC, piek | **393 A** | RMS 278 A; dimensionerend voor de meting en de trip |
| Invloed van de MSP op de bankstroom | < 1 % | `test_msp_insertion…` |

## 3. Trappen: verlies, stroomverdeling, SOA

- Per trap 2 posities × N FET's. Verlies per trap: 2·I²·R_DS(on)/N. Bij N = 8 en 278 A: **38,7 W per trap**, 77 W voor beide;
  de heetste FET (verdelingsfactor 1,2 [A]) **3,5 W** (`test_stage_losses…`). Een HiCap-puls van ~6 s geeft dus ~0,5 kJ in de MSP:
  een thermisch-capacitief probleem, geen stationair probleem.
- **Parallelle FET's** delen goed **zolang ze volledig in geleiding zijn** (positieve TC van R_DS(on)). In lineair
  bedrijf onder het nul-TC-punt trekt de warmste FET meer stroom (current hogging). Daarom geldt TS-PROT-12 hier
  ook: de UVLO van de gatevoeding ligt boven de V_GS van de R_DS(on)-specificatie, zodat een wegzakkende rail de trap
  nooit lineair stuurt.
- **Afschakelen van een fout stroomafwaarts** (bypass op het patchpaneel): 536 A piek (accu-worstcase) / 547 A
  (HiCap, ESR 2 mΩ [A]); **67–68 A per FET** gedurende µs (`test_msp_interrupts…`). Toets tegen de SOA-curve van het
  gekozen part bij de clampspanning [V].
- Elke FET krijgt een eigen gateweerstand (oscillatie tussen parallelle FET's onderdrukken). De gatedriver moet de totale gatelading N·Q_G per
  positie binnen de latency-aanname kunnen ontladen [V].

## 4. Body-diodes en faalmechanismen

| Mechanisme | Gevolg | Detectie / maatregel |
|---|---|---|
| Eén FET van een paar geleidt niet (gate niet gestuurd, driver defect) terwijl de andere aan staat | stroom loopt in één richting via de body-diode: ~0,8 V × 278 A ≈ **220 W** in die positie [A] | V_DS van de trap: aan-toestand ≤ 0,20 V bij 393 A; body-diode ≥ 0,5 V [A]: venster bestaat (`test_body_diode_conduction…`) → trip |
| FET kortgesloten | één trap blokkeert nog maar in één richting | de andere trap blokkeert (enkelfoutveilig); pre-arm diagnose (§5) |
| FET open (incl. body-diode) | trap geleidt niet | fail-safe; diagnose ziet het in beide polariteiten |
| Avalanche bij uitschakelen zonder (voldoende) clamp | FET-schade | TVS per trap, gedimensioneerd op ½·L·I² inclusief de INDUCTIVE-modus (§9) |
| Lineair bedrijf door een wegzakkende gatevoeding | current hogging, thermische runaway | UVLO boven het R_DS(on)-specificatiepunt (TS-PROT-12) |
| Dubbele fout: in elke trap een kortgesloten FET | geleidt in één richting (`test_a_double_fault_can_conduct`) | buiten de SFC; latente fouten vóór elk armen opsporen; de zekering blijft de backup |

## 5. Pre-arm diagnose
Cellen uit, ontlaadpad aan als gedefinieerde last, precharge-schakelaar uit. Alle 16 gatepatronen van de vier
FET-posities worden aangeboden. Bij elk patroon wordt gekeken of er stroom loopt (V over het ontlaadpad). De stroom wordt
begrensd door de bron en R_dis, niet door de trappen, dus elk patroon is veilig.
- **AC:** elke enkelfout is detecteerbaar (`test_ac_diagnosis…`).
- **DC:** alleen een kortgesloten FET die in deze polariteit alleen met zijn body-diode meedoet, blijft latent. Het systeem
  blokkeert die polariteit dan nog wél, en de fout wordt zichtbaar bij de andere polariteit (`test_dc_diagnosis…`).
  Eis: diagnose bij **elk** armen, met de actuele polariteit.

## 6. Hardware-interlock en fail-safe gedrag
GATE_EN (beide trappen) = AND van: heartbeat_ok, gate_supply_ok, oc_latch_clear, imd_ok, rcm_ok, isolation_switch_closed,
estop_ok, temperature_ok, arm_command. Alle signalen zijn **actief hoog "ok"**: een losse draad, een spanningsloze
sensor of een MCU in reset levert "niet ok" en dus **uit** (`test_interlock_default_is_off…`).

| Gebeurtenis | Gedrag |
|---|---|
| Uitval AUX / gatevoeding | gate pull-downs + UVLO → beide trappen uit; HEARTBEAT valt weg → alle cellen uit (2–6 ms) |
| MCU-crash (MSP of controller) | heartbeat stopt (softwaregegenereerd, TS-PROT-11) → interlock uit |
| Sensorfout (NTC open/kort, RCM-voeding weg) | het "ok"-signaal valt weg → uit |
| Tegenspraak tussen de twee stroommetingen (MSP-shunt ↔ Σ cellen, TS-MEAS-05) | firmwaretrip (tweede laag, geen hardware-eis) |
| Hulpcontact van de isolatieschakelaar opent | interlock uit vóór de hoofdcontacten scheiden (D-06, als het part een vooreilend hulpcontact heeft) |

## 7. Koeling van de MSP-FET's
Eigen koellichaam, **los van** het GoodWe-weerstandskoellichaam (dat blijft voor de weerstanden, HW-001). Opties:
TOLL/HSOF (onderzijde gekoeld) via thermische via's en een isolerende pad naar een aluminium plaat, of TO-247/TO-220 door
uitsparingen in de print rechtstreeks op het koellichaam met isolatiefolie. Rekenhulpen en vergelijking: HW-004 §4. Het
koellichaam is **CHASSIS** (TS-SAFE-12); de isolerende pads horen bij de barrière die de IMD bewaakt.

## 8. Metingen op de MSP (detail: MET-001)
Ingangs- en uitgangsspanning per pool; V_DS per trap (differentieel); Kelvin mV/HV over de isolatieschakelaar per pool
(HW-005); absolute stroom via een shunt tussen de sources van de retourtrap (snelle trip + CH11-functie, C-06);
optioneel RCM; NTC's op de isolatieschakelaar, de busbars, de FET's en het koellichaam (geïsoleerde uitvoering).

## 9. Inductieve transiënten
Bij onderbreken komt ½·L·I² (+ wat de bron tijdens het clampen levert) in de trap-TVS terecht: 0,3 µH lus bij 536 A ≈ 43 mJ
vóór de bronbijdrage. In de INDUCTIVE-modus (ADR-0014) komt daar 0,39 J bij (10 µH, 280 A). Daarvoor is een eigen
clamp over de spoel verplicht. De clampspanning van de MSP-TVS bij werkelijke foutstroom is **niet** bekend: hetzelfde
probleem als HDA2-04 (`ClampPoint`, O-39).

## 10. Functioneel uitschakelen ↔ galvanische scheiding
De MSP schakelt **functioneel**: lekstroom, geen luchtspleet, kan kortsluiten. De isolatieschakelaar **scheidt galvanisch**. Bij
≤ 22,6 V is er geen schokgevaar; de scheiding dient voor het energierisico (HiCap 25,6 kJ, accu) en voor veilig patchen.
Patchen alleen met de isolatieschakelaar open (bedieningsvoorschrift; de topologieverificatie volgt toch vóór het armen).
