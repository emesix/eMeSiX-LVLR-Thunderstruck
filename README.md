# eMeSiX-LVLR Thunderstruck

**Smart AC/DC Load Cell bank — Holistic Engineering.**
*Cheap Cheap, Modular, Repairable, Self-Diagnosing. Cheap Cheap mag. Dirty Ground niet.*

Zelfstandig meetinstrument: tien identieke, galvanisch zwevende load cells (elk 2 × 1,2 Ω / 100 W
extern, 0,6 Ω) die via een handmatig 4 mm-patchpanel in serie/parallel worden geschakeld, plus een
onafhankelijk referentiekanaal CH11 voor de totale DUT-stroom en -spanning. Primaire toepassing:
simulatie van auto-/motoraccu- en startmotorbelasting (0–16 V DC beide polariteiten, 0–16 V RMS AC).
De BMW R 1150 RT (`eMeSiX-Bike`) is de eerste DUT, niet de enige.

Vervangt **LVLR-PL240** (8 gewogen kanalen, zie `docs/history-pl240.md`).

## Status

**V0.1 — ontwerpfase.** Er is geen hardware, er is geen firmware en er is niets besteld. Alle getallen
zijn rekenreferenties met gemarkeerde aannames (`src/thunderstruck/params.py`: REQ / ASSUME / VERIFY).
Geen productieorder vóór de ontwerpreview en de kwalificatie van twee prototypes (ADR-0001).

## Structuur

| Pad | Inhoud |
|---|---|
| `docs/requirements.md` | requirements met ID's (TS-…) |
| `docs/adr/` | architectuurbeslissingen ADR-0001…0006 |
| `docs/open-issues.md` | open vragen, aannames en eerstvolgende stappen |
| `docs/history-pl240.md` | herkomst: wat uit PL240 is overgenomen of vervallen |
| `src/thunderstruck/` | rekenmodules: `power`, `sense`, `protection`, `topology` |
| `tests/` | pytest: elke rekenclaim in de docs heeft een test |
| `hardware/kicad/` | (nog leeg) KiCad-project na componentselectie |

## Gebruik

```sh
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```
