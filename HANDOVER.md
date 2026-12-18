# HANDOVER — actuele stand (bijgewerkt 17-12-2026, Claude)

Levend document volgens `AGENTS.md`. De volledige overdracht van de architectuursynchronisatie (de acht vragen van de brief)
staat in `docs/sync/HANDOVER-2026-12-13.md`.

## Start fase hoofdcontroller (16-12-2026, branch `claude/main-controller`)
- **Randvoorwaarden (Vincent):** bestelmoment JLCPCB **16-01-2027**, samen met LC200 RC2; budget op; modulair en
  repareerbaar is een must; proportioneel (hobby-/labinstrument, geen industriële overkill).
- **Route A gekozen:** MCB (hoofdcontroller, `SYS_GND`) + CH11-print (CH11 + IMD, `ISO_GND_11`) via JLCPCB; zekering,
  scheider en busbars los ingekocht; MSP alleen een aansluiting.
- **Voorstel, niet aanvaard:** `docs/hardware/HW-017-hoofdcontroller-systeemarchitectuur.md` (architectuur, interfaces,
  beslispakket §8, planning §9) en `docs/safety/SFMEA-001.md` (S-1…S-28). Rekenwerk: `main_controller.py`,
  `tests/test_main_controller.py`.
- **Review ChatGPT op PR #4 verwerkt (16-12):** AGREE met route A; vier correcties (CA-51…CA-56): de verificatie
  vergelijkt nu CH11-U én -I per masker met nulpunt- en geldigheidscontrole; bankstroom zonder MSP 279,8 A DC /
  395,7 A piek; N-1 per pad en bron (`residual_path_verdict`); heartbeatherstel pas na verse bevestiging van alle
  modules (S-26). Open punten O-56…O-60. Volgende stap na de besluiten: requirements en componentselectie.
- **Vervolgreview (17-12):** vrijgavepoort `verify_for_release` (CA-57); D-14 is geen ingangseis maar toegevoegde
  waarde per BOM-regel; middenvoeding met getapte koperrails (HW-017 §6.1, onderzoeken); ruimte voor een sommatiekern
  (D-05). Hoofdgebruik 10P1S + HiCap blijft geblokkeerd tot O-33 (keuze route a/b, Vincent).
- **Derde review (17-12) + opdracht Vincent:** vrijgavepoort eist het actuele sessiekenmerk (CA-58); S-16 gesplitst in
  S-27 (Q101 kort → bodydiode Q102) en S-28 (D101 kort → alleen CH11 ziet het), oordeel over het hele pad
  `residual_path_verdict_full` (CA-59, O-61). **Bijsturing Vincent (17-12):** LC200 en weerstanden zijn een gegeven;
  de MCB detecteert en bemiddelt (HW-017 §7, reacties R1…R5). HiCap × 10P1S is een profielbesluit (O-33, CA-60).
- **Fysieke foutdetectie (Vincent 17-12, HW-017 §7.1, CA-61):** verschilstroom DC + AC met één LEM om beide busbars
  (D-05 besloten: wel), spanningsval per pool over de scheider (profiel en trend), open weerstand uit R = U/I. Gewikkelde
  weerstanden falen open of naar de behuizing, niet in kortsluiting. LEM-type open (O-62).
- **Onderzoek stroommeting (HW-018, 17-12):** S1 hoofdstroom (shunt of LEM, blindstroom in AC: fase bepaalt alles, O-63),
  S2 verschilstroom (fluxgate-LEM om beide busbars), 3D-mal = centrering + isolatie (O-64). Inventaris van functies uit
  de LC200-fase die nu bij de MCB horen: HW-018 §7. Vragen aan Vincent: HW-018 §8.
- **Modulaire hardware (HW-019, Vincent 17-12):** MCB + vermogenspadmodule (vermogensprint met meet-piggyback en
  optionele geïsoleerde scope-piggyback naar BNC) + gekochte fancontroller + 1–2 LC200's als RLC-cel (derde kabelarm).
  V1…V5 potentiaalvrij; scheider ontworpen tweepolig (start enkelpolig). Open: O-65 (frequentie), systeembus, O-66.
- **Vierde review (17-12, CA-62…CA-68):** arm C overal doorgevoerd (HC-1, herstel, interlock, maskers/R3 alleen RES);
  CAP-cel alleen na gemeten stap V_DA − V_B + ontlaadweerstand; BNC's geïsoleerd (IMD meet tegen CHASSIS, mantel = PE);
  V2 = trend pluspad, `contact_state` vraagt meetstroom; fasekalibratie nooit op de eigen bank; RLC-stroom apart begrensd;
  RS-485 arm C: 161 mV < 200 mV → segment per arm (O-67). Open: systeembus, O-65 (voorstel 10/100 kHz), O-67.
- **Componentselectie MCB deel 1 (HW-020, 17-12):** voorlopige keuzes uit HW-019 aangenomen als P; MCU-voorstel
  STM32G0B1CBT6 (DS13560: 6 USART met DE, USB FS crystal-less; C2847904, 1 178 op voorraad); SP3485/TPS709/B2412S
  hergebruikt van de LC200. Deel 2: voedingsboom, eFuses, buffers, SATA-geslacht (tegen echte kabel), TVS ≥ 26,4 V.
- **Vijfde review (17-12, CA-69…72):** PA1-conflict USART2_DE/USART4_RX → proefindeling USART1/2/3 armen, USART6
  systeembus, USART5 reserve (HW-020 §2.1); G070/G0B1K alleen herontwerpoptie; ontbrekende arm C blokkeert herstel nu;
  CAP-grenzen eindig en positief; TS-MCB-06 per O-67-variant. RD6006 voorlopig apart via USB.
- **AUDIT-002 + zesde review (18-12, CA-73…79):** check_all.sh faalt nu op oude rapporten, exitcodes en een vuile boom
  (negatieve proef: 6 × FAIL); stopgeheugen met SN74LVC1G74 na de AND (+ TIM1-break); LOOP_OK met Schmitt-ingang en
  normaal geplaatste testjumper; R_out 150 Ω (datasheetmarge 43 mV); IMON 390/680 (RC2-waarden); TPS-fout vasthouden;
  restenergie na STOP (tot 12,8 kJ per weerstand, SFMEA bevinding 10) en gedeelde koeling (132 W) → HiCap × 10P1S blijft
  dicht; vrijgavepoort: exact tien RES, bevestigde maskers, onafhankelijk schaalpunt; NaN/teken/geleidende bank opgelost.
  Strenge audittoets: 2 van 29 open, beide met reden. A2-01…12 in `docs/open-issues.md`.
- **Zesde ronde (17-12):** SATA-tekst gecorrigeerd (uitgangen parallel, adergroepen gescheiden); fancontroller zelfstandig,
  tacho optioneel; HW-017 §9: drie printen + scope-piggyback optioneel, prioriteitentabel, O-33 parallel.
- **HW-020 deel 2 (§5):** alleen 3V3 (224 mA) via LMR38010; ingang AO4485 + SMBJ28A (TVS-datasheet VERIFY);
  4 × TPS27S100B (armen A/B/C + piggyback, 0,71–1,27 A, IMON via deler, foutniveau ≤ 3,27 V); 2 × SN74LVC08 voor
  interlock + heartbeat-AND, LOOP_OK als draadlus door STOP/hulpcontact; R_out 330 Ω; trigger DNP met LC200-onderdelen.
- **Busbars (HW-018 §5, Vincent 17-12):** dimensioneren naar het koellichaam (77–100 W → ≤ 41,8 A RMS); 25 mm²
  koper-equivalent ruim genoeg (puls 222 A / 10 s: +3,9 K); standaard aardrail met voorgeboorde gaten. De µΩ zitten in de
  verbindingen. **Concept TS-MCB-01…15 en TS-CH11-01…09** in
  `docs/requirements.md` (status P).
- **Wacht op Vincent:** D-01, D-06, D-09, D-10, D-11/12 (formeel sluiten), N-1…N-4 (HW-017 §8). De requirements
  zijn concept en laten die besluiten open.
- Volgende stap: componentselectie voor de onderdelen die niet van een open besluit afhangen (MCU, RS-485, buffers,
  24 V-verdeling), met datasheet en LCSC-voorraad.

## Afsluiting ontwikkelfase LC200 RC2 (16-12-2026, opdracht Vincent)
**LC200 RC2 is bevroren.** Geen ontwerpwijzigingen meer, geen bestelling en geen merge zonder Vincents expliciete
opdracht. Volgende fase: de hoofdcontroller, zie **`HANDOVER-MAIN-CONTROLLER.md`**.

**Definitieve release candidate:**

| Wat | Waarde |
|---|---|
| Broncommit printen en fab-pakket | `2a6e2db` (HW-016 §10) |
| Regressie | `04c0b4f`: 488 passed, 3 xfailed; ruff schoon; generator reproduceert; ERC ×3 = 0; DRC + pariteit ×3 = 0/0/0 (`docs/sync/results/`, commit `036be1e`) |
| Fab-pakket | `hardware/lc200/kicad-rc2/fab/{power,controller}/`: Gerbers, boorbestanden, jobbestand (2 oz / 1 oz), BOM, CPL, `*_polarity.csv`, assemblagetekeningen |
| Vermogensprint | 4 lagen, 50 × 82,5 mm, 2 oz buiten / 1 oz binnen; 91 machinaal geplaatst, 11 handmontage |
| Controller | 2 lagen, 50 × 82,5 mm; 37 machinaal, 4 handmontage (J303, J601, J702A/B) |
| Board-to-board | Samtec CES-107/106-01-S-D onder de controller + TSW-107/106-07-L-D (HW-016 F-1) |
| Systeemconnector | Hanbo SATA-019M-15PS1BY (C56202643), 2,80 mm overstek (HW-016 F-2) |
| Handassemblage | `docs/hardware/WI-001-lc200-rc2-handassemblage.md` (Sn63Pb37/Sn60Pb40, voorlopige temperaturen) |
| Kosten 15 sets | ≈ $530–615 exclusief btw, ≈ $35–41 per module (printen en verzending ASSUME, exacte prijs uit de offerte) |

**Administratieve overdracht:** commit `e289474` (afsluiting en besluit HC-1), regressie vastgelegd in `5a04638`:
488 passed, 3 xfailed; ruff schoon; generator reproduceert; ERC ×3 = 0; DRC + pariteit ×3 = 0/0/0. Deze regel is
daarna toegevoegd.

**Fabricagekandidaat getagd:** `lc200-rc2-fab-candidate` → `04c0b4f`.
- Het is de commit waarop de regressie draaide.
- KiCad-bestanden en fab-pakket zijn identiek aan broncommit `2a6e2db`. Daarna zijn alleen de STL's en één STL-test
  veranderd.

**Besluit HC-1 (Vincent 16-12):**
- individuele modules worden via RS-485 bestuurd en uitgeschakeld;
- bij verlies van communicatie wordt de actieve test afgebroken en stoppen beide gedeelde heartbeatlijnen;
- geen wijziging aan LC200 RC2;
- TS-PROT-11 is herzien; zie ook FMEA L-15.

**D-01…D-15 blijven open voor de nieuwe ontwikkelfase.**

**Geplande besteldatum: 16-01-2027** (Vincent). **Open fabricagevoorwaarden, in volgorde:**
1. Bestelpakket naar JLCPCB: offerte met DFM-beoordeling van de Gerbers (4 lagen, 2 oz / 1 oz, 0,15 / 0,15 mm op de
   buitenlagen; I-4, F-3). Keurt JLCPCB af, dan wordt F-3 weer een blokkade.
2. **Orderstop:** SATA-pinout (P1 aan de sleutelkant) bevestigen aan een echt exemplaar van C56202643 (HW-016 §9).
3. Voorraad opnieuw ophalen vlak voor de bestelling (`bom_rc2.py --fetch`, I-2). CES-1xx-01-**S**-D: de -L-D-variant had
   geen voorraad.
4. Inkoop buiten JLCPCB: banaanbus ≥ 30 A, torens, brug (I-3); CES/TSW-07 en SATA (handonderdelen).
5. Fabricageakkoord van Vincent.

**Kwalificatiepunten (eerste 2 sets, blokkeren de bestelling niet):**
- C-1 t/m C-10, C-12 t/m C-16: zie HW-015 §7.3 en HW-016 §7/§10;
- C-11 is vervallen en vervangen door C-15;
- de heartbeat-foutproef (HW-010 §7);
- de kwalificatiematrix LOAD/BYPASS (HW-013 §6).

Per requirement staat het bewijs en het open punt in **`docs/verification/VM-001-lc200-rc2.md`**.

**Bijgewerkt bij de afsluiting:**
- `docs/requirements.md`: TS-LC-09 nieuw; RC2-notities bij TS-AUX-01, TS-LC-01/03, TS-PROT-10/11;
- ADR-0002 (barrière op de controller), ADR-0007 §10 (besteldatum), ADR-0009 #3 (toren 10 mm), ADR-0015
  (uitvoering);
- FMEA-001 (L-1…L-15, LC200 RC2);
- `docs/open-issues.md` (synchronisatie 16-12, O-53…O-55) en `docs/design-freeze-criteria.md` (stand RC2);
- VM-001 (nieuw);
- WI-001.

## Stand 16-12-2026, avond (RC2, PR #3): blokkades gesloten — advies GO voor fabricage
- **Ingang: `docs/hardware/HW-016-lc200-rc2-final-pre-order-review.md` §9–§10.**
- **F-1:** Samtec CES-1xx-01-S-D aan de onderzijde van de controller + TSW-1xx-07 op de vermogensprint. Gaten en
  posities zijn ongewijzigd, de vermogensprint is niet opnieuw gerouteerd.
- **F-2:** Hanbo SATA-019M-15PS1BY (C56202643), THT-footprint volgens de tekening, 2,80 mm over de rand (besluit
  Vincent); de controller is opnieuw gerouteerd (sweepuitkomst `passes` 50).
- **F-3:** eerst de DFM-beoordeling van de Gerbers door JLCPCB in de offerte (I-4), geen strengere regels vooraf.
- **F-4:** LED-polariteit expliciet in `*_polarity.csv`, getest tegen de CPL.
- **Handassemblage:** `docs/hardware/WI-001-lc200-rc2-handassemblage.md` (Sn63Pb37, voorlopige temperaturen).
- **Kosten 15 sets:** ≈ $530–615 exclusief btw (printen en verzending ASSUME). Exacte prijs volgt uit de offerte.
- **Niet bestellen, niet mergen** zonder Vincents expliciete opdracht.

## Stand 16-12-2026 (RC2, PR #3): Final Pre-Order Review — advies NO-GO
- **Ingang: `docs/hardware/HW-016-lc200-rc2-final-pre-order-review.md`.**
- **Elektrisch in orde:**
  - pinout en behuizing van alle IC's, FET's, dioden en LED's onafhankelijk tegen de datasheets gecontroleerd, geen
    afwijking;
  - J701 ↔ J702: 26/26 pinnen uitgelijnd met hetzelfde net;
  - DRC, ERC en pariteit schoon.
- **Drie fabricageblokkades:**
  - **F-1:** J702A/B mist de BCS-`-D-PE-BE`-staartrijen (0,30"); J702A past dan niet op zijn plek;
  - **F-2:** J303 is SMD, alleen THT-SATA is leverbaar;
  - **F-3:** vermogensprint 0,15 mm spoor en afstand op de buitenlagen, onder de JLCPCB-regel voor 2 oz.
- **Pad naar GO (HW-016 §9):**
  - Vincent: de BCS-footprinttekening (of de terugval van HW-012 §4) en de keuze van de SATA-connector;
  - daarna herplaatsing van de kolom J701/J702, THT-footprint voor J303, herrouteren met 2 oz-regels, BOM TSW-17;
  - JLCPCB-offerte;
  - delta-review.
- **Gesloten:**
  - A-4 als PCB-orderstop (blijft inkoop);
  - A-5 en A-6 op tekening (PS401 ≈ 10,5 mm hoog);
  - A-7.
- **Gecorrigeerd:** het jobbestand in het fab-pakket gaf 1 oz op alle lagen, nu 2 oz / 1 oz.
- **Kosten 15 + 15** (`bom_rc2.order_cost`): onderdelen + assemblage 284 USD bekend; met printen en verzending
  (ASSUME) 379–464 USD. Exacte prijs volgt uit de JLCPCB-offerte.
- **Niet bestellen, niet mergen.**

## Stand 16-12-2026 (RC2, PR #3): release candidate voor de Final Design Review
- **Ingang voor de review: `docs/hardware/HW-015-lc200-rc2-release-candidate.md`** (routing, koper, DfR,
  productievoorbereiding, afwijkingen, bevindingen A/B/C/D, bewezen/aangenomen/fysiek).
- **Beide printen volledig gerouteerd:** DRC (alle ernstniveaus), open verbindingen en schematic-pariteit 0/0/0. ERC
  van beide schema's 0 fouten, 0 waarschuwingen.
- **Vermogensprint: plaatsing aangepast** (opdracht Vincent 16-12). Vast gebleven: maten, gaten, aansluitingen,
  interboard en tussenruimte, koel- en isolatiezones. Wat er veranderd is:
  - satellieten direct na hun anker, met de gate-lus eerst;
  - U401 bij de 12V-ingang;
  - de NTC-filters bij J701B;
  - TH201 boven de Q101-source (afwijking, HW-015 §6);
  - het Kelvin-paar compleet voorgerouteerd;
  - een F.Cu-keep-out over ISO_GND_RS.

  Het routeerpunt (`PACK_MARGIN` 0,375 / `ROUTE_MARGIN` 0,015) is een selectie uit een sweep. Na een wijziging opnieuw
  sweepen (HW-015 §2, D-2). De eigen maze-router is gestopt en uit de kandidaat gehaald.
- **Fabricagepakket (kandidaat, geen bestelling):** `hardware/lc200/kicad-rc2/fab/{power,controller}/`.
- **Orderstops (HW-015 §7.1):**
  - A-1 Samtec-footprints;
  - A-2 SATA-onderdeel;
  - A-3 koperopbouw 2 oz / 1 oz;
  - A-4 bus en brug;
  - A-5 connectorfootprints tegen tekening;
  - A-6 PS401-hoogte;
  - A-7 pin-1-controle in de FDR.
- **Kandidaatcommit:** `b245fe2` ("Check results for 0c5c50b"; broncommit cf3913c + 071a8f5).
- Herstelpunt vóór de herplaatsing: 630f4b5 (18 open).
- **Niet bestellen, niet mergen** zonder Vincents definitieve akkoord.

## Stand 15-12-2026 (RC2, PR #3): proefpassing en HW-014
- **Proefpassing:** drie mock-ups op het GoodWe-koellichaam, gemeten 62,93 mm (MEASURED). Dat is te krap onder 70 mm.
  Verklaring in HW-014 §1: het budget miste PS401 (+2,0), de klem lag los (+0,2) en FDM (+0,23).
- **HW-014 (GO Vincent 15-12, §7):**
  - tussenruimte **10 mm** in plaats van 20, stack 52,5 mm;
  - M6-torens en M3-afstandhouders van 10 mm;
  - TSW-post C 15,91 (venster 13,56–15,93, lead style VERIFY);
  - reservering voor koelribben onder Q101/Q102 (9,3 mm);
  - luchtkanaal onder de vermogensprint, met luchtramen in het platform van de klem.
  - Geen elektrische wijziging en geen verschuiving op de printen.
  - Nog VERIFY: PS401-hoogte, Samtec-pinlengte, M6-draadverbinding in de toren, isolatieafstand cel ↔ CHASSIS.
  - Thermische kwalificatie meet ook de in- en uitgaande luchttemperatuur (HW-010 §7).
  - Geen verdere mechanische optimalisatie zonder aanleiding uit de nieuwe proefpassing.
- **Vermogensprint (16-12):** TP101 uit de koelzone en de CA-33-vensters zijn gedaan, en de generator is verbeterd
  (vias, In1-vlak, randkeepout). De routing had toen nog ~23 open verbindingen (inmiddels 0, zie 16-12).
- **STL's** voor Bambu Studio staan ook in `~/Downloads/lc200-rc2-print/` (geen repo-pad).

## Stand 14-12-2026 (RC2, PR #3)
- **RC2 = vermogensprint (4 lagen) + controller (2 lagen), elk 50 × 82,5 mm** (HW-010; 82,5 is het minimum met dit
  frame). Stack 60,5 mm in de behuizing van 70 mm, tussenruimte 20 mm (standaard M6-toren).
- **Beide printen herplaatst (HW-013 §9).**
  - Controller voorlopig gerouteerd: DRC + pariteit 0/0/0 (HW-013 §11).
  - Vermogensprint alleen geplaatst (DRC 0 overtredingen; ontbrekende verbindingen zijn een WARN zolang
    `PLACEMENT_ONLY` in de printmap staat).
- **STL-set 1:1 (HW-013 §10):** `hardware/lc200/mech/lc200-rc2-stl/`. Bevat de printen, het frame, de assemblage en een
  mal voor tien modules. Voor de fysieke controle en de scan van het koellichaam, vóór de routing.
  Printbare losse delen in `print/` en revisiegegevens in `MANIFEST.json` (HW-013 §11). De definitieve mechanische
  vrijgave volgt na de proefpassing.
- **RA-002 (13/14-12):** sanity-audit. E1/E2/R22 opgelost, de bevindingen zijn ingedeeld volgens de scopecorrectie van
  Vincent (geen hardwarematige temperatuurtrip, de software-reset blijft).
- **HW-012:** print-op-print via Samtec BCS (bottom-entry) + TSW-20, opgesplitst in 2 × 7 + 2 × 6.
- **HW-013:** LOAD/BYPASS met een derde banaanaansluiting **J107 (RES_LO)** en een standaard 4 mm-brug op A–B.
  - Het deksel wordt een patchpaneel.
  - `config_modes.py` met tests; conceptmodel `hardware/lc200/mech/concepts/`.
  - Twee audits verwerkt (§4b, §5). Kwalificatiematrix in §6.
- **Besloten door Vincent (14-12, HW-013 §8):** optie (a), ADR-0007/0009 bijgewerkt, vrijgave in drie stappen (15 → 2 → 13). Architectuur vastgesteld.
- **Volgende werk:**
  - de STL's printen en passen, en de scan van het koellichaam inpassen;
  - daarna beide printen routeren;
  - partselectie bus en brug.
- **Was open (nu besloten):**
  - optie (a)/(b)/(c) voor de torens in de SYS-kant van de controller (beide audits adviseren (a));
  - de partkeuze voor banaanbus en brug (orderstop);
  - de update van ADR-0007 en ADR-0009 #4;
  - de keuze tussen "2 prototypes vóór de order" en "15 sets, 13 pas vrijgeven na de kwalificatie".
- **Niet bestellen, niet mergen** zonder Vincents definitieve akkoord.

## Stand (13-12-2026, prioriteitswijziging Vincent: LC200 rev. A prototype; historisch, RC1)
- **Branch:** `claude/lc200-rev-a-prototype`, gestapeld op `claude/architecture-sync-2026-12-13`; aparte PR ter review
  (niet mergen, niet bestellen zonder opdracht van Vincent). MSP-, fluxgate-, precharge- en RLC-werk ligt stil.
- **Inhoud:**
  - schema met de HDA-002-CA's (CA-35 4 × 100 Ω, CA-40 DNP-TVS) en Vincents besluiten (geen F101, 2,5 mm²-draadpads,
    NTC-pads onderzijde);
  - layout en routing 50 × 107 mm, 4 lagen;
  - JLCPCB-pakket in `hardware/lc200/kicad/fab/lc200-rev-a-rc1/`;
  - documentatie: **HW-007** (release candidate, blokkades per stap, vragen V-1…V-7).
- **Controle:** `tools/check_all.sh` draait nu ook DRC met schema-pariteit (0/0/0) en `tests/test_pcb_rev_a.py`.
- **Proefpas V-1 (13-12):** STL-dummy, paarmal en envelop in `hardware/lc200/mech/lc200-rev-a-rc1/`, generator `mech_rev_a.py`.
  Verwachte bevinding: J103/J105 liggen boven het weerstandslichaam (HW-007 §8, voorstel B). Wacht op Vincents print en meting.
- **RA-001 (13-12):** risicoanalyse op eigen ontwerpfouten. Blokkerend vóór bestelling: R1 (montagegaten/isolatie), R2, R3
  (MCU op veiligheidsnodes), R4 (rekenfout LDO), R6/R8 (RS-485), controle R19. Voorstel: RC2 na akkoord van Vincent.
  Prijsindicatie in HW-007 §9.
- **HW-008 (13-12), voorstel:** Design for Rework voor RC2. Ontwerpregels (serie-element in een veiligheidspad alleen als
  open veilig is: nooit op OC_N/Kelvin/barrière), 18 bestukte basic parts, 8 DNP, 29 testpads, ~$2–3 voor 15 prints.
  ChatGPT's modulaire MCU-idee (Black Pill e.d.) niet in RC2: USB op celpotentiaal; eventueel later ADR-0015. Wacht op Vincent.
- **HW-009 + ADR-0015 (13-12), studie/voorstel:** A monolithisch+DfR / B vermogen+controller / C drie lagen. Advies: B als
  de hoogte ≥ ~35 mm boven de vermogensprint is (hele trip-keten op de vermogensprint, 19 netten over 2 × 13, SYS-domein
  naar de controller), anders A; C afgewezen. Wacht op Vincent (hoogte, keuze).
- **ADR-0015 aanvaard (Vincent, 13-12): variant B.** Ontwerpbasis RC2 in HW-010: 70 mm behuizing (stack 60,4 mm, marge
  9,6 mm), +10 mm tussen de prints, gecodeerde box header 2 × 13 met flatcable, SWD alleen via een USB-isolator, 15 + 15
  prints $363–481 (ESTIMATE). Open: proefpas, audit. Generator gesplitst (stap 1a, `generate.py --rc2` → `hardware/lc200/kicad-rc2/`); volgende stap: RA-001-correcties + DfR (1b).
- **Systeemkabel (Vincent 13-12):** SATA-voedingssplitter (18 AWG, 5 aders: AUX24/SYS_GND/A/B/HEARTBEAT), één
  connector per controller; SYNC/RSV vervallen (HW-010 §2a). Printconnector niet bij JLCPCB: handsoldeerdeel.
- **R21 opgelost (Vincent 13-12):** AUX = aparte gestabiliseerde 24 V/5 A (120 W) voor het hele systeem; de Arrinew-lader
  is een testobject (~€30), geen AUX. PS401 blijft. Begroting 60,8 W worst case (10 × LC200 + 35 W reserveringen), HW-010 §10.
- **De stand hieronder (architectuursync) blijft geldig**; het LC200-schema en de layout zijn op uitdrukkelijk verzoek van
  Vincent wél gewijzigd (vervangt de bevriezing D-12 voor rev. A).

## Stand architectuursync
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

## Wacht op (bijgewerkt 16-12-2026)
1. **Vincent:**
   - JLCPCB-offerte en DFM;
   - fysieke SATA-controle;
   - fabricageakkoord;
   - bestelling, gepland 16-01-2027.
2. **Vincent, volgende fase:** de open besluiten voor de hoofdcontroller (`HANDOVER-MAIN-CONTROLLER.md` §5), voorop D-01
   (MSP) en D-09 (CH11). HC-1 is besloten.
3. **Fysieke metingen** die nog openstaan (HiCap-ESR O-32, koellichaam O-27, weerstanden O-26): zie `docs/open-issues.md`.

*Historisch (stand 13-12, grotendeels ingehaald door RC2):* audit van de architectuursynchronisatie door ChatGPT, de
besluiten C-01…C-17 / D-01…D-15 (nog open, zie hierboven), en de vragen V-1…V-7 uit HW-007 (RC1).
