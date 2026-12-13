# eMeSiX-LVLR Thunderstruck

**Smart AC/DC Load Cell bank — Holistic Engineering.**
*Cheap Cheap, Modular, Repairable, Self-Diagnosing. Cheap Cheap mag. Dirty Ground niet.*

Productfamilie rond de **eMeSiX-LC200**: een zelfstandige, stapelbare, galvanisch zwevende AC/DC-belastingsmodule
(2 × 1,2 Ω / 100 W, 0,6 Ω / 200 W, U/I/T-meting, banaanbussen, RS-485-daisy-chain; ADR-0007).
**Thunderstruck** is de eerste implementatie: 10 × LC200 in een GoodWe-dock, geschakeld met banaankabels
(notatie nPmS: 10P1S … 1P10S, ADR-0010), plus het onafhankelijke referentiekanaal **CH11**. Primaire toepassing:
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
| `docs/scope.md` | **intended use**: primaire en secundaire scope, wat niet vereist is |
| `AGENTS.md`, `HANDOVER.md` | samenwerkingsafspraken Vincent/Claude/ChatGPT en actuele overdracht |
| `docs/safety/` | Single Fault Analysis (SFA-001), FMEA-001 (centrale vermogensketen, voorstel) |
| `docs/verification/capabilities.md` | beschikbare testmiddelen en proportionele verificatie |
| `docs/design-freeze-criteria.md` | voorwaarden voor de design freeze van hardware rev. A |
| `docs/requirements.md` | requirements met ID's (TS-…) |
| `docs/adr/` | architectuurbeslissingen ADR-0001…0010; **ADR-0011…0014 voorgesteld** (MSP, RCM/IMD, precharge, RLC-modi) |
| `docs/open-issues.md` | open vragen, aannames en eerstvolgende stappen |
| `docs/features/` | features, bijv. FEAT-001 actieve topologietest |
| `docs/hardware/` | HW-001: GoodWe-donor; HW-002: LC200 rev. A; HW-003: MSP functioneel; HW-004: RSP-takstromen/koeling; HW-005: isolatieschakelaar; HW-006: donor/RLC |
| `docs/sync/` | SYNC-001: architectuursynchronisatie 13-12-2026 (conflicten C-xx, open beslissingen D-xx) en testresultaten |
| `docs/metrology/` | MET-001: meetketenoverzicht |
| `docs/reviews/` | CDR-001, AUDIT-001 (zelfaudit), REVIEW-002 (onafhankelijk), HDA-001 en HDA-002 (onafhankelijke audits), met disposities |
| `docs/components/` | componentonderzoek met bron-URL's (momentopnames) |
| `docs/corrective-actions.md` | register van corrigerende acties (reviews, CDR) |
| `LICENSING.md` | CERN-OHL-W-2.0 (hardware) / MIT (software) / CC BY 4.0 (docs) |
| `docs/history-pl240.md` | herkomst: wat uit PL240 is overgenomen of vervallen |
| `src/thunderstruck/` | rekenmodules: `power`, `sense`, `protection`, `topology`, `modules`, `identity`, `discovery`, `emc`, `verification`, `switch_platform`, `uncertainty`, `safety`, `lc200_rev_a`, `thermal`, `layout`; sync: `branch_currents`, `msp`, `precharge`, `isolation_switch`, `residual`, `rlc_modes` |
| `tests/` | pytest: elke rekenclaim in de docs heeft een test |
| `hardware/lc200/kicad/` | LC200 rev. A: KiCad-project, gegenereerd uit `tools/lc200_design.py` (HW-002) |
| `hardware/lc200/mechanical/` | parametrisch frame (nog leeg; na de 3D-scan) |
| `hardware/ch11/` | referentiemodule (nog leeg) |
| `firmware/{lc200,controller}/` | modulefirmware en controller/WebUI (nog leeg) |
| `docs/{calibration,verification}/` | kalibratie- en verificatieprocedures (nog leeg) |

## Gebruik

```sh
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
tools/check_all.sh          # volledige controle incl. generator-determinisme en KiCad-ERC
```
