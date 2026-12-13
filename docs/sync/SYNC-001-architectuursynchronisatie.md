# SYNC-001 — Architectuursynchronisatie en impactanalyse (13-12-2026)

Bron: synchronisatievoorstel van de gebruiker na overleg met ChatGPT (13-12-2026), plus de onafhankelijke audit
HDA-002 (ChatGPT, op de openbare `master`). Uitgevoerd door Claude op de lokale repository.

**Status: VOORSTEL.** De nieuwe subsystemen (MSP, fluxgate-RCM, precharge/diagnosepad, RLC-modi,
isolatieschakelaar-monitoring) zijn **functioneel uitgewerkt en doorgerekend**, maar **niet aanvaard**. Ze botsen
deels met eerdere gebruikersbesluiten (§4). Die conflicten zijn hier vastgelegd en **niet stilzwijgend opgelost**.
Geen PCB-layout, geen Gerbers, geen bestelling, geen definitieve componentkeuze.

Labels zoals in HW-001/HW-002: **[F]** fysiek vastgesteld, **[B]** berekend (met test), **[A]** aangenomen,
**[V]** te verifiëren, **[DS]** gelezen in de fabrikantdatasheet (bron vermeld).

## 1. Baseline (fase 1)

| Controle | Resultaat |
|---|---|
| Branch / status | `master`, schoon; 3 commits vóór `origin/master` (Gitea): `43762e0`, `46e3503`, `5ad02b4` niet gepusht. GitHub-kopie is een herschreven geschiedenis (andere hashes) |
| Baseline-commit | `5ad02b4` (licentieteksten) |
| pytest vóór de sync | **222 passed** in 4,5 s (lokaal, `uv run pytest -q`) |
| ruff | `ruff check` en `ruff format --check`: schoon |
| KiCad 10.0.8 ERC (`lc200.kicad_sch`) | **0 errors, 0 warnings** (zelf uitgevoerd, niet alleen de repo-claim) |
| Reproduceerbaarheid generator | `generate.py` (zonder `--pcb`) in een kopie opnieuw gedraaid: **lege diff**, de committed bladen zijn deterministisch |
| Netlijst KiCad = bron | `test_committed_schematic_matches_design` geslaagd (90 netten) |
| pytest na de sync | **289 passed, 1 xfailed** (strikt; O-39); volledige controle met `tools/check_all.sh`, uitvoer in `docs/sync/results/` |

**Inventaris.** ADR-0001…0010, requirements (TS-…), SFA-001, HW-001 (GoodWe-donor), HW-002 (LC200 rev. A),
reviews CDR-001/AUDIT-001/REVIEW-002/HDA-001, open issues O-01…O-38, register CA-01…CA-32, freeze-criteria,
system-BOM (skelet), componentonderzoek, rekenmodules in `src/thunderstruck/` en het gegenereerde KiCad-project.
Er zijn **geen simulaties** (SPICE/FEM) in de repo; alle "simulaties" zijn analytische Python-modellen.

**Bewijsklassen in de huidige repo.** Gemeten: alleen de massa van het koellichaam (2,2 kg), de opdruk van de
weerstanden ("100W 1.2ΩJ") en de fysieke pasvorm van tien paren (foto's). Al het andere is berekend, aangenomen of
uit een datasheet gelezen. **Niets is VERIFIED** in de zin van het CA-register.

## 2. Vertaling van de nieuwe architectuur naar de repo

| Subsysteem (sync) | Bestaand in de repo | Nieuw document | Model + test |
|---|---|---|---|
| Main Switching PCB (MSP) | ontbrak; centrale beveiliging was zekering + handmatige scheider (ADR-0004 #5) | ADR-0011, HW-003 | `msp.py`, `test_msp.py` |
| Busbars 263 A @ 16 V | ADR-0007 §3, HW-001 §4 (263 A nominaal) | HW-003 §2 | `test_263_a_is_the_nominal_value…` |
| Primaire MOSFET-trappen aanvoer + retour | ontbrak | ADR-0011, HW-003 §3–5 | `test_every_single_fet_fault…` |
| Resistor Switching PCB (RSP) | **= de LC200-schakelprint (ADR-0009, HW-002)**, zie C-07 | HW-004 | `branch_currents.py`, `test_branch_currents.py` |
| Isolatieschakelaar + Kelvin + temperatuur | TS-SAFE-06 (handmatige DC-lastscheider), O-25 | HW-005 | `isolation_switch.py` |
| Lekstroombewaking AC/DC (fluxgate) | uitdrukkelijk **geen** standaardvereiste (HDA-001) | ADR-0012 | `residual.py` |
| Softstart / precharge / diagnose | topologietest met RD6006 (ADR-0005/0010) | ADR-0013 | `precharge.py` |
| MOSFET-koeling apart koellichaam | O-35, HW-002 besluit 15 | HW-003 §7, HW-004 §4 | via/pad-rekenwerk |
| Weerstandskoeling GoodWe 2,2 kg | HW-001 (ongewijzigd) | — | `test_thermal.py` |
| Donorcomponenten | HW-001 §1 (deels) | HW-006 | `rlc_modes.DONOR` (weigert ongemeten waarden) |
| RLC-uitbreiding, RAW-modus | ontbrak | ADR-0014, HW-006 | `rlc_modes.py` |
| Metrologie en veiligheid | ADR-0006 (CH11), TS-MEAS-*, SFA-001 | MET-001, FMEA-001 | diverse |
| Audit HDA-002 | — | `docs/reviews/HDA-002.md` | tests in `test_lc200_rev_a.py`, `test_protection.py` |

## 3. Belangrijkste rekenresultaten (B, met test)

| Grootheid | Waarde | Test |
|---|---|---|
| Bankstroom 10P1S, 16 V DC, nominaal (0,6 Ω, switch warm 8,5 mΩ) | **263 A** (de waarde uit de brief) | `test_263_a_is_the_nominal…` |
| Idem worstcase (−5 % weerstanden, koude switch, MSP N = 8) | **278 A DC** | idem |
| Idem bij 16 V RMS AC, piek | **393 A** (dit onderbouwt het CH11-doel ±400 A, O-31) | `test_ch11_400_a_target…` |
| Maximale stroom door **één cel**, elke configuratie, elk masker, elke overgang | **28,0 A DC / 39,6 A piek** | `test_no_mask_or_transition…` |
| Maximale stroom door **één weerstand** (ook met open partner) | 14,0 A DC / 19,8 A piek | `test_resistor_bound…` |
| Trip-window LC200 over alle tolerantiehoeken | +49,0 … +53,8 A (nominaal 51,4 A) | `test_trip_window_tolerance_corners` |
| MSP: enkelfout in een van de 8 FET-posities (kort of open) | **blokkeert altijd beide richtingen** | `test_every_single_fet_fault…` |
| MSP: piek bij onderbreken van een bypass stroomafwaarts (accu-worstcase, voorbeeldtrip 450 A, 2 µs) | 536 A (HiCap 547 A); 67–68 A per FET bij N = 8 | `test_msp_interrupts…` |
| Precharge 47 Ω bij 16 V / 230 V | 0,34 A, 5,4 W / 4,9 A, **1 126 W** | `test_47_ohm_example…` |
| Reststroom van 6 mA bij 280 A | relatieve fout ≤ 2,1·10⁻⁵ (93 dB) → alleen één kern om heen- én retourgeleider | `test_mA_residual…` |

## 4. Conflictregister (bestaand ↔ nieuw)

Niet opgelost tenzij er "voorstel" staat; ook een voorstel vraagt een besluit van de gebruiker.

| # | Conflict | Bestaand | Nieuw | Voorstel Claude |
|---|---|---|---|---|
| C-01 | **Elektronische hoofdschakelaar** | HDA-001: "geen automatische hoofdcontactor zonder aangetoonde noodzaak"; HDA-002: "niet corrigeren door een contactor"; scope: BOM-uitbreiding alleen bij aantoonbare noodzaak | MSP met twee schakeltrappen | De functionele noodzaak is nu **aantoonbaar** (model): (1) 10P1S met een vastgelopen cel-FET wordt enkelfoutveilig voor élke bron, ook de accu (O-33, TS-SAFE-11); (2) een bolted frame-pad bij een geaard chassis loopt door een MSP-trap en is onderbreekbaar (SFA-001, rij "PE + andere pool"); (3) een bypass stroomafwaarts (patchpaneel, busbars) is elektronisch af te schakelen in plaats van alleen door de zekering. **Besluit van de gebruiker nodig.** |
| C-02 | **Fluxgate-RCM** | HDA-001: "geen tweede centrale stroomsensor of fluxgate als standaardvereiste"; HDA-002 idem | AC/DC-reststroom via fluxgate | In het zwevende systeem ziet een RCM de **eerste** fout niet (0 A); de IMD (TS-SAFE-02) wel. Voorstel: IMD blijft de veiligheidsfunctie; RCM als **optioneel kanaal** (footprint/doorvoer voor één kern), verplicht pas in de 230 V-variant. |
| C-03 | **Budget €500** (TS-SYS-06) | systeem-BOM is nog grotendeels TBD | MSP (2 × N FET's, 2 geïsoleerde domeinen, koellichaam), fluxgate, isolatieschakelaar, monitoring | Niet te beoordelen zonder prijzen; **geen prijzen verzonnen**. Eerst offerte/catalogus (O-07). Mogelijk conflict met de scope. |
| C-04 | **230 V AC** | TS-SYS-05: mains uitgesloten in V0.1; LC200 is op 16 V gedimensioneerd (TVS 26 V, FET 80 V) | 230 V als afzonderlijke variant | Volledig gescheiden variant; **geen enkele rev. A-component** is ervoor geschikt. Geen impact op rev. A; niet verder uitgewerkt dan de precharge-dimensionering. |
| C-05 | **"263 A"** als ontwerpstroom | HW-001: 263 A nominaal (B) | brief: "maximaal berekende stroom 263 A" | 263 A is **nominaal**. Dimensioneer MSP en busbars op **278 A DC / 393 A piek** (tolerantie, AC). |
| C-06 | **CH11 ↔ absolute stroommeting MSP** | ADR-0006: aparte CH11-module | MSP met "onafhankelijke meting van de absolute belastingsstroom" | Voorstel: de MSP-retourtrap krijgt een shunt tussen de sources (zelfde patroon als de LC200) en **vervult de CH11-functie**. Dan is er één centraal meetpunt. Besluit nodig (ADR-0006 open). |
| C-07 | **Definitie RSP** | ADR-0007/0009: één schakelprint **per cel** (LC200), modulair | "Resistor Switching PCB, lokale schakelcellen" | Claude leest RSP = LC200-schakelprint. Was één print met tien cellen bedoeld, dan botst dat met ADR-0007 (modulair, open source, vervangbaar). Besluit nodig. |
| C-08 | **Diagnosepad ↔ topologieverificatie** | ADR-0005/0010: RD6006 (5 V / 3 A) als testbron | precharge/diagnosepad uit de DUT-bron | Verschillend doel. Het diagnosepad vindt kortsluiting en open, maar kan geen ontbrekende cel in 10P1S zien (2 mV verschil, `test_precharge_cannot_resolve…`). **Beide blijven.** |
| C-09 | **Isolatieschakelaar onder last** | TS-SAFE-06: "handmatige, voor DC gekwalificeerde **last**scheider"; O-25 stelde de vraag al | mechanische isolatieschakelaar met bewaking; de MSP schakelt | Voorstel: de scheider schakelt **stroomloos** (de MSP onderbreekt), maar moet 278 A / 393 A piek gesloten voeren en de kortsluitstroom tot de zekering doorlaten (I_cw). Een hulpcontact dat vóór de hoofdcontacten opent, meldt dit aan de interlock (D-06). |
| C-10 | **CA-nummering HDA-002** | CA-31 en CA-32 bestaan al (HDA-001) | HDA-002 stelt CA-31…CA-40 voor | Hernummerd naar **CA-33…CA-42** (`docs/reviews/HDA-002.md`). |
| C-11 | **HDA2-02 knooppuntdelers** | TS-DIAG-02 (gebruikersbesluit): grof V_DS met 16,6 mV/LSB | HDA-002: topweerstand 2 MΩ (halveert de resolutie) | De abs-max-claim klopt niet: de TLV9064 (SBOS839N, voetnoot 2) staat ingangen buiten de rails toe mits ≤ 10 mA; 1 MΩ begrenst tot ~76 µA bij 80 V. **Voorstel: geen 2 MΩ**; wel VERIFY van de spanningsvastheid van de 0603-weerstand. Zie HDA-002.md. |
| C-12 | **FET-koelpad** | TS-MECH-01: geen extra heatspreader zonder aangetoonde noodzaak; HW-002 besluit 15: PCB-koper | HDA2-01: DNP-thermische interface reserveren | Geen BOM-uitbreiding, alleen een mechanische reservering: verenigbaar. Wel een layoutconsequentie (TS-SAFE-12 bij metaal). |
| C-13 | **Primaire LDO** | HW-002 besluit 12 (2 × 100 Ω) | HDA2-03: 4 × 100 Ω | Bevestigd met de datasheet (θJA 212,1 °C/W, SBVS186H): 108 K bij continu zenden. **Aanvaard**, maar het schema wordt pas aangepast na deze sync (fase "geen PCB op oude architectuur"). |
| C-14 | **Reststroombewaking ↔ aardlekbeveiliging** | — | "lekstroombewaking" | Een RCM in dit instrument is **geen gecertificeerde RCD** en wordt nooit zo genoemd (ADR-0012). |
| C-15 | **Massanetten MSP** | CLAUDE.md/ADR-0002: vaste lijst massanetten | MSP heeft twee nieuwe zwevende domeinen (aanvoer- en retourtrap) | Voorstel: `ISO_GND_21` (aanvoer), `ISO_GND_22` (retour), `ISO_GND_11` (CH11 als die apart blijft). Vereist een aanvulling op ADR-0002 (D-10). |
| C-16 | **Accu in 10P1S** | TS-SAFE-11: niet toegelaten | MSP maakt het enkelfoutveilig (model) | Beperking **blijft** tot de MSP fysiek gekwalificeerd is. |
| C-17 | **Precharge "softstart" bij een resistieve last** | — | softstart als functie | De bank is resistief; er valt niets voor te laden, behalve in de modi FILTER en CAPACITIVE. In RAW is het pad een **diagnosepad**. Benaming in de docs: "precharge/diagnosepad". |

## 5. Open ontwerpbeslissingen

| # | Beslissing | Opties / voorstel | Blokkeert |
|---|---|---|---|
| D-01 | MSP aanvaarden (C-01) | ja / nee / alleen footprint | MSP-schema, systeem-BOM |
| D-02 | Plaats van de MSP in de keten | voorstel: zekering → isolatieschakelaar → MSP → busbars (HW-003 §1) | MSP-schema |
| D-03 | FET-type en aantal per positie | voorbeeld N = 8 IPT012N08N5 (verliezen 38,7 W per trap bij 278 A); alternatief: TO-247 op een apart koellichaam | MSP-layout, koellichaam |
| D-04 | MSP-tripdrempel | > 1,1 × 393 A; voorbeeld 450 A | MSP-schema |
| D-05 | RCM wel/niet en type (C-02) | optioneel kanaal; type nog niet vastleggen (brief §4) | MSP-mechaniek (kerndoorvoer) |
| D-06 | Isolatieschakelaar: type, hulpcontact, I_cw (C-09) | stroomloos schakelend, met vooreilend hulpcontact | MSP-interlock |
| D-07 | Precharge-weerstand | 47 Ω / 10 W is alleen een rekenvoorbeeld | MSP-schema |
| D-08 | Grenzen voor de meetbrug over de open scheider | i_lek en V_down bij één kortgesloten weerstand | HW-005 |
| D-09 | CH11 in de MSP of apart (C-06) | voorstel: in de MSP | ADR-0006, MSP |
| D-10 | Namen van de massanetten (C-15) | `ISO_GND_21/22/11` | elk MSP-schema |
| D-11 | Definitie RSP (C-07) | voorstel: = LC200 | — |
| D-12 | HDA-002-schemawijzigingen in LC200 rev. A (CA-35 LDO, CA-33 DNP-koelvlak, CA-40 RS-485/AUX-footprints) | doorvoeren na D-01/D-11 | LC200-layout |
| D-13 | RLC-hardware in rev. A | alleen een aansluitpunt/klem voorzien, geen componenten (ADR-0014) | dock-mechaniek |
| D-14 | Budget opnieuw vaststellen (C-03) | na offertes | systeem-BOM |
| D-15 | Accu in 10P1S toelaten na MSP-kwalificatie (C-16) | — | TS-SAFE-11 |

## 6. Traceerbaarheid opdracht → resultaat

| Fase | Resultaat |
|---|---|
| 1 Baseline | §1 van dit document; `docs/sync/results/` (pytest, ruff, ERC) |
| 2 MSP | ADR-0011, HW-003, `msp.py`, 16 testfuncties |
| 3 RSP | HW-004, `branch_currents.py`, 12 testfuncties (o.a. alle 1 024 maskers per topologie); correctie "max 26,7 A" → nominaal (ADR-0007, TS-PWR-01) |
| 4 Isolatieschakelaar | HW-005 (meetconcept, FMEA, karakterisatieprocedure), `isolation_switch.py` |
| 5 Precharge / diagnose | ADR-0013, `precharge.py` |
| 6 Donor / RLC | HW-006, ADR-0014, `rlc_modes.py` |
| 7 Metrologie en veiligheid | MET-001, ADR-0012, `residual.py` |
| 8 Audit en oplevering | requirements (TS-MSP/ISW/PRE/RCM/RLC), FMEA-001, HDA-002.md, CA-33…42, O-39…O-52, freeze-criteria, `docs/components/bom-candidates-2026-12-13.md`, care package met `HANDOVER.md`; `tools/check_all.sh` |
