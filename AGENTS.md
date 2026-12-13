# AGENTS.md — Samenwerkingsafspraken Vincent · Claude · ChatGPT

Geldt voor iedereen (mens of AI) die aan deze repository bijdraagt. De inhoudelijke projectregels staan in
`CLAUDE.md` en gelden voor alle agents, niet alleen voor Claude.

## Rollen

| Wie | Rol | Mag | Mag niet |
|---|---|---|---|
| **Vincent** | eigenaar, beslist, fysieke validatie | mergen naar `master`, ontwerpbesluiten (D-xx) en conflicten (C-xx) afhandelen, bestellen | — |
| **Claude** (op de host van Vincent) | implementatie, documentatie, rekenmodellen, tests, KiCad-generator, uitvoeren van `tools/check_all.sh` | branches `claude/*`, PR's openen, reviews beantwoorden | mergen naar `master`; architectuurwijzigingen als aanvaard markeren |
| **ChatGPT** (via GitHub) | onafhankelijke technische verificatie en audit | branches `chatgpt/*`, PR-reviews, issues, correctievoorstellen | mergen naar `master`; architectuurwijzigingen als aanvaard markeren |

*"Claude doet de implementatie en documentatie, ChatGPT de onafhankelijke verificatie, Vincent de fysieke validatie."*
Twee AI's die het eens zijn, vormen nog geen bewijs. Alleen een meting of een fabrikantdocument is bewijs.

## Git en GitHub
- **GitHub (`emesix/eMeSiX-LVLR-Thunderstruck`) is de gezamenlijke bron.** `master` is de geaccepteerde baseline.
- Werk op `claude/<onderwerp>` of `chatgpt/<onderwerp>`, nooit rechtstreeks op `master`. Elke wijziging loopt via een PR.
- **Alleen Vincent merget.** Een goedgekeurde review is een advies, geen besluit.
- **E-mailprivacy:** commits op GitHub gebruiken `1113726+emesix@users.noreply.github.com` voor Vincent. Agents gebruiken
  hun eigen no-reply-identiteit of een `Co-Authored-By`-regel. Zet nooit persoonlijke e-mailadressen in commits, docs of resultaten.
- De lokale Gitea-kopie heeft door de privacyherschrijving **andere commit-hashes**. Verwijs in GitHub altijd naar GitHub-hashes.
- Geen force-push op `master`. Een force-push op je eigen branch mag alleen zolang er nog geen review op staat.

## Issues en PR's
- **Issues:** één bevinding of één open beslissing per issue. Noem in de titel de ID uit de repo (bijv. `D-01`, `C-11`, `O-39`, `HDA2-05`).
- **PR-beschrijving:** wat, waarom, welke ID's, de bewijsklasse per claim, de uitvoer van `tools/check_all.sh` (of de reden waarom die
  niet kon draaien), en wat **niet** is gecontroleerd.
- **Review-uitkomst per bevinding:** AGREE / DISAGREE (met reden en bron) / NEEDS-MEASUREMENT. Een meningsverschil wordt
  vastgelegd, niet weggepoetst; Vincent beslist.
- Bevindingen die het ontwerp raken, komen in het register (`docs/corrective-actions.md`, `docs/open-issues.md`) via een PR, niet alleen in
  een issue-thread.

## Inhoudelijke regels (samenvatting; leidend is `CLAUDE.md`)
- Documentatie in het Nederlands, code en identifiers in het Engels.
- **Verzin geen** datasheetwaarden, pinouts, LCSC-nummers, prijzen of testresultaten. Parameters krijgen REQ / ASSUME / VERIFY / MEASURED.
  Citeer de bron: document en revisie, bijv. "SBOS839N".
- Elke rekenclaim in de docs heeft een pytest. Een test bewijst het model, niet de hardware. Hardwarestatus wordt pas VERIFIED/CLOSED
  na een fysieke meting.
- KiCad: nooit een generiek GND-symbool (ADR-0002). Het KiCad-project wordt gegenereerd uit `hardware/lc200/kicad/tools/lc200_design.py`.
- Geen claims over compliance of productierijpheid. Geen bestelling of productieorder zonder expliciete opdracht van Vincent.
- **Bevroren tot de sync-besluiten (D-01, D-11, D-12) zijn genomen:** het LC200-schema en de PCB-plaatsing.

## Overdracht
`HANDOVER.md` in de root is de **actuele** overdracht. Werk die bij in elke PR die de stand verandert. Oudere overdrachten blijven in
`docs/sync/`.

## Reproduceren
```sh
uv sync
tools/check_all.sh   # pytest, ruff, generator-determinisme, KiCad ERC (kicad-cli 10)
```
Een agent zonder shell (ChatGPT via GitHub) vermeldt in de PR dat de controle niet is gedraaid. Claude draait hem dan op de host
en zet de uitvoer in de PR.
