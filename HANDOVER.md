# HANDOVER — actuele stand (bijgewerkt 13-12-2026, Claude)

Levend document volgens `AGENTS.md`. De volledige overdracht van de architectuursynchronisatie (de acht vragen van de brief)
staat in `docs/sync/HANDOVER-2026-12-13.md`.

## Stand
- **Branch:** `claude/architecture-sync-2026-12-13`, PR naar `master` (niet gemerged). Basis = GitHub-`master` `15e97c2`.
- **Inhoud:** SYNC-001 (architectuursynchronisatie, **voorstel**), ADR-0011…0014 (voorgesteld), HW-003…006, MET-001, FMEA-001,
  HDA-002-disposities, rekenmodellen met tests, `tools/check_all.sh`, `AGENTS.md`.
- **Controle** (op de host, `tools/check_all.sh`): 289 passed, 1 xfailed (strikt, O-39), ruff schoon, generator deterministisch,
  KiCad 10.0.8 ERC 0/0.
- **Ongewijzigd en bevroren:** het LC200-schema en de plaatsing (D-12).

## Hash-mapping (lokaal Gitea ↔ GitHub)
Door de e-mailprivacyherschrijving verschillen de hashes. In docs/results genoemde lokale hashes:

| Lokaal | GitHub | Commit |
|---|---|---|
| `5ad02b4` | `15e97c2` | licentieteksten (basis) |
| `76ccb0b` | `fcadfe0` | architectuursynchronisatie + HDA-002 (`docs/sync/results/summary.txt` noemt `76ccb0b`) |
| `0047ea3` | `76688f3` | controleresultaten |
| `f77bb05` | `78224b4` | HANDOVER voor het care package |

## Wacht op
1. **ChatGPT:** onafhankelijke audit van de PR. Prioriteiten P0: faalgedrag MSP-trappen, maximale stroom per cel, interlock en
   isolatiearchitectuur. P1: meetketen/lekstroom/contactweerstand, thermiek/donor (zie `docs/sync/HANDOVER-2026-12-13.md`, slot).
2. **Vincent:** besluiten C-01…C-17 / D-01…D-15 (`docs/sync/SYNC-001-architectuursynchronisatie.md` §4–5), voorop D-01 (MSP ja/nee)
   en D-11 (RSP = LC200?). Fysieke metingen: zie de handover §7.
3. **Claude:** na de besluiten de uitgestelde HDA-002-schemacorrecties (CA-33, CA-35, CA-40) en eventueel het MSP-schema.
