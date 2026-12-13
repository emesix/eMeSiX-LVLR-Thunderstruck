# ADR-0012 — Reststroombewaking (RCM), isolatiebewaking (IMD) en aardlekbeveiliging (RCD)

Status: **Voorgesteld** (sync 13-12-2026). Conflict C-02 met HDA-001/HDA-002 ("geen fluxgate als standaardvereiste").
Model: `src/thunderstruck/residual.py`.

## Drie verschillende functies

| Functie | Wat ze meet | Werkt bij een **eerste** fout in het zwevende systeem? | Status in Thunderstruck |
|---|---|---|---|
| **IMD**: isolatiebewaking (TS-SAFE-02) | weerstand DUT+ en DUT− ↔ CHASSIS, met een schakelbare brug | **ja**: ziet de fout vóór er stroom loopt | **veiligheidsfunctie** (besloten, O-24) |
| **RCM**: reststroombewaking (fluxgate rond aanvoer + retour) | I_aanvoer − I_retour | **nee**: geen gesloten pad, dus 0 A (`test_floating_system_first_fault…`) | voorstel: optioneel kanaal |
| **RCD**: gecertificeerde aardlekbeveiliging | idem, met gecertificeerde afschakeling | n.v.t. (netsystemen) | **wordt niet geclaimd** |

## Waar een RCM wél iets toevoegt
- Een **geaard chassis + geaarde andere pool** (SFA-001, de rij die nu door inhibit vóór het armen wordt afgevangen):
  de reststroom is dan **bolted** (kA), niet mA (`test_earthed_chassis_and_other_pole…`). De MSP-trap in die pool kan
  onderbreken; het RCM-signaal is een tweede, onafhankelijke trigger naast de stroomgrens.
- Een **aardverbinding die pas tijdens de test ontstaat** (scoopmassa, voertuigmassa) en een stroomvoerend lek
  veroorzaakt: de IMD meet periodiek, de RCM continu.
- De **230 V-variant** (TN-net): daar is reststroom de normale foutvorm.

## Meettechnische eis (als het kanaal er komt)
- mA bij 280 A: relatieve fout ≤ 2,1·10⁻⁵, 93 dB dynamisch bereik (`test_mA_residual…`).
- **Eén kern om beide geleiders** (sommatie). Twee absolute sensoren aftrekken geeft bij 0,1 % mismatch al 280 mA
  schijnreststroom.
- Positiegevoeligheid van de geleiders in de kern en verzadiging door de DC-stroom zijn de beperkende factoren [V].
- Type en meetbereik worden nu nog **niet** vastgelegd (brief §4).

## Voorgesteld besluit
De IMD blijft de veiligheidsfunctie voor het zwevende systeem. De RCM is een optioneel, ondersteunend kanaal: de
mechanische doorvoer voor één kern om beide busbars wordt gereserveerd, de elektronica niet. Verplicht alleen in de
230 V-variant. Geen claim van aardlekbeveiliging.
