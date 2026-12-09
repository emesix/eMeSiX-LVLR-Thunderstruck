# Herkomst: LVLR-PL240 → Thunderstruck

LVLR-PL240 (v0.2, 05-12-2026) is gespecificeerd in `eMeSiX-Bike/extensions/2026-12-05-ssb-lvlr/lvlr-pl240.md`,
met de rekenreferentie in `eMeSiX-Bike/lvlr/dac.py` en de requirements LVL-01…06 in `eMeSiX-Bike/docs/requirements.md`.
Status sinds 09-12-2026: **superseded** door Thunderstruck (gebruikersbesluit). De ontwerpgeschiedenis blijft
daar staan.

| PL240 | Thunderstruck |
|---|---|
| 20 × 1,2 Ω / 100 W, besteld | **ongewijzigd**: 10 cellen × 2 parallel |
| GoodWe GW2500-NS-koellichaam en -kast | **ongewijzigd** (O-08) |
| 8 kanalen, gewichten (1,4,1,4,2,3,2,3), één massa | **vervallen**: 10 gelijke zwevende cellen + patchpanel |
| 4 × INA228 per groep | **vervallen** voor de cellen. INA228 is nog een kandidaat voor CH11 (ADR-0006) |
| Thermisch RC-model (LVL-05), voorspellende SOA, weigeren met "TOEDELOEDOEKIE !!!" | **overgenomen** als firmware-eis (nog niet in de requirements uitgewerkt) |
| Hardware-pulstimeout, fail-off, onafhankelijke hulpvoeding (LVL-04) | **overgenomen**: TS-SYS-04, TS-PROT-01/07, TS-ISO-01 |
| HIL via START_RELAY (LVL-06) | **blijft** de interface aan de kant van eMeSiX-Bike. Thunderstruck krijgt een hardware-triggeringang (nog te specificeren) |
| Inductantie van draadgewonden weerstanden (τ = L/R) | **overgenomen** in ADR-0004 (lus-L, clamp) |
