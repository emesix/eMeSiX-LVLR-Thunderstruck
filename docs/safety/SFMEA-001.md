# SFMEA-001 — Systeem-FMEA hoofdcontroller en centrale keten (16-12-2026)

**Status: VOORSTEL, modelniveau.** Bijgewerkt na de review van ChatGPT op PR #4 (16-12). Architectuur: HW-017 (route A, zonder MSP). Zelfde opzet als FMEA-001: **geen
RPN-getallen**, want de kansen zijn onbekend en worden niet verzonnen. Per regel: effect, detectie, maatregel, bewijs.
Wat al in SFA-001 (framefouten, vastgelopen cel-FET, overspanning) of FMEA-001 (M-1…M-20 MSP, L-1…L-15 LC200 RC2)
staat, wordt hier alleen aangehaald.

## 1. Systeemgrens en veiligheidsfuncties

**Binnen de grens:** 24 V-voeding, MCB, CH11-print (CH11 + IMD), systeemkabel (2 SATA-armen), 10 × LC200 als zwarte doos
met bekend gedrag (HANDOVER-MAIN-CONTROLLER §2.5), hoofdzekering, scheider, busbars, patchpaneel, PC/UI, de gebruiker
(testprofiel, patchen). **Buiten:** de DUT zelf, behalve als bron met een bronklasse.

**Veilige toestand:** alle LC200's uit (in BYPASS: R ingevoegd), melding, herstart geblokkeerd.

| SF | Veiligheidsfunctie | Keten |
|---|---|---|
| SF-1 | cellen uit bij commando, fout of communicatieverlies | MCB-firmware → RS-485; heartbeat → beide armen (HC-1) |
| SF-2 | armen alleen na geslaagde precheck | ID/registry (T-4), topologie (T-8), bronspanning (T-11), bron × topologie (T-12), isolatie (T-13), AUX |
| SF-3 | isolatiefout → alles uit, latch | IMD → IMD_OK → interlock → heartbeat |
| SF-4 | externe bypass onderbreken | **alleen de hoofdzekering** (zonder MSP) |
| SF-5 | thermische inhibit | LC200-NTC's → MCB-firmware (T-15) |
| SF-6 | overspanning van de bron melden | CH11 → MCB; **alleen melden**, niet onderbreken (SFA-001) |
| SF-7 | lokale bescherming per cel | LC200-trip/latch/UVLO, autonoom (ADR-0015 #1) |

## 2. Faalwijzen

| # | Item / faalwijze | Systeemeffect | Detectie | Maatregel | SF | Bewijs |
|---|---|---|---|---|---|---|
| S-1 | MCU-hoofdlus draait, maar een bewakingstaak hangt of levert oude data | heartbeat loopt door terwijl een bewaking stilstaat | — zonder maatregel | toestemming per ronde verbruikt; per taak een vers, geldig resultaat binnen de eigen deadline; oude vlag, herhaald frame of antwoord van een andere node telt niet (sequentienummer + node-ID); interne window-watchdog (HW-017 §4.2) | SF-1 | firmwaretest: één taak bevriezen terwijl bus en UI doorlopen |
| S-2 | MCU hangt helemaal / reset / brown-out | heartbeat stopt → alle cellen uit | LC200 HB_OK | pull-down op HB_SW; GPIO bij reset hoogohmig | SF-1 | TS-PROT-09/11, proto |
| S-3 | AND-poort of buffer vast hoog/laag (na de AND) | statisch niveau → cellen uit | geen antwoord-/statusverlies; interlocktest | ladingspomp in de LC200 (C505 blokkeert DC, C506 ontlaadt via R510) | SF-1, SF-3 | ADR-0004 #6, `test_heartbeat_loss…` (vanaf aangenomen beginspanning); laatste flank, opstart en afvaltijd meten |
| S-4 | `INTERLOCK_OK` vast hoog vóór de AND (logica kort naar hoog) | `HB_SW` gaat gewoon door: SF-3 vervalt latent | interlocktest vóór het armen: **elke ingang apart** forceren, effect op **beide fysieke uitgangen** controleren | FMEA-001 M-10 | SF-3 | proto |
| S-5 | Heartbeat-uitgang oscilleert zelf, of breuk/sluiting naar A/B waarbij dataflanken de pomp voeden | heartbeat zonder software; ook bij werkende communicatie kan HB ontbreken of vals aanwezig zijn | — (een teruglezing op de MCB ziet geen breuk achter het meetpunt) | HEARTBEAT naast SYS_GND in de kabel; HW-010 §7 op **beide armen met verkeer**, HB_OK gemeten aan het verre eind, op de andere arm en op de gedeelde rail | SF-1 | L-6, NEEDS-MEASUREMENT |
| S-6 | Heartbeatader van één arm kort naar A/B/SYS_GND | die arm: HB_OK valt af of krijgt valse flanken (L-7); de andere arm deelt dezelfde RS-485-bus | communicatie- en statusverlies → HC-1: afbreken, beide armen stoppen | aparte buffer + R_out per arm begrenst de bufferstroom (`test_heartbeat_series_resistor_budget`), maar **isoleert de bus niet**; foutisolatie niet bewezen | SF-1 | L-7, NEEDS-MEASUREMENT |
| S-7 | RS-485 dood (master vast zendend, module vast dominant, kabel open), op welke arm ook (A, B, C) | geen commando's | timeouts | HC-1: actieve test afbreken, **alle** heartbeats stoppen | SF-1 | L-15, proto |
| S-8 | 24 V te hoog (> 26,4 V) | alle tien PS401's tegelijk buiten bereik: **common cause** | AUX-meting MCB → armen geweigerd, heartbeat stop | gestabiliseerde voeding ingesteld 24,0 ± 0,5 V; voorstel TVS + zekering per arm | SF-2 | HW-010 §10, proto |
| S-9 | 24 V weg of te laag | LC200 UVLO → uit; MCB brown-out | AUX-meting | default-off overal | SF-1 | TS-SYS-04 |
| S-10 | Kortsluiting in één SATA-arm (24 V ↔ SYS_GND) | arm valt uit → 5 modules uit | zekering per arm; communicatieverlies → HC-1 | zekering per arm (HW-017 §4.4) | SF-1 | proto |
| S-11 | CH11-stroom verkeerd: offset, versterkingsfout, dode meting, NaN | verkeerde balanscontrole (T-14), verkeerde referentie | **laag bereik:** ruwe nulpuntcontrole vóór auto-zero, geldigheid en volledigheid, I per masker (`test_verification_rejects_a_dead_or_offset_ch11`); vrijgave alleen met het volledige plan (`verify_for_release`). **Hoog bereik:** alleen plausibiliteit Σ P / KVL | kalibratie; nulpunt- en geldigheidscontrole in de verificatie | SF-2 | model (test), proto |
| S-12 | CH11-spanning leest verkeerd (deler open, ADC-fout) | **T-11 keurt een te hoge bron goed** | U per masker tegen de voorspelling (model aangepast; vóór de review vergeleek `verify` de spanning niet, tegenvoorbeeld ChatGPT). Kleine fouten binnen het venster blijven onzichtbaar | arm-check alleen na geslaagde verificatie in dezelfde sessie; in LOAD extra vergelijking met de open-klemspanning van een LC200 (single-open); **niet in BYPASS** (V_A−V_B = 0) | SF-2, SF-6 | `test_verification_rejects_a_dead_or_offset_ch11`, proto |
| S-13 | Geïsoleerde voeding of link van de CH11-print weg — of: de gedeelde referentie verschuift terwijl de link geldige frames en IMD_OK levert | geen of verkeerde CH11 en IMD | uitval: link-timeout, IMD_OK laag (actief-hoog). Verschuiving: alleen via plausibiliteit en IMD-zelftest | armen geweigerd; tijdens test: afbreken. Voeding, referentie, stilstaande data en open Kelvin-draad apart beproeven | SF-2, SF-3 | NEEDS-MEASUREMENT |
| S-14 | IMD-brug defect (open of verloopt) | eerste framefout onzichtbaar (latent) | IMD-zelftest met bekende testweerstand bij elk armen | TS-SAFE-09 | SF-3 | M-15, proto |
| S-15 | IMD ziet de bank niet met de scheider open; segmenten achter open cellen alleen via de V-sense-delers | pre-arm isolatietest onvolledig | — | isolatietest met de scheider dicht en de cellen uit; dekking van zwevende segmenten kwantificeren (HW-017 §5.1) | SF-3 | O |
| S-16 | Geleidend pad met alle gates uit (gezamenlijke warmte op één koellichaam: bevinding 11): één BYPASS-R over de bron (tot 449 W), of een vastgeleidende LOAD in serie met een uitgeschakelde BYPASS (13,3 A bij 16 V) | stroom loopt door tot een mens de scheider opent | CH11-stroom ≠ 0 na "alles uit"; de BYPASS-shunt ziet 0 A (meet alleen de FET-tak) | **N-1:** per pad en bron `residual_path_verdict` (alleen de weerstand) en `residual_path_verdict_full` (het hele pad); *refused* en *open* → profiel geweigerd. Twee enkelfouten apart: S-27, S-28 | — (geen centrale afschakeling) | L-14, `test_stuck_load_in_series_with_bypass`, `test_single_bypass_resistor_across_the_source`, `test_resistor_verdict_is_not_a_path_verdict` |
| S-17 | Externe bypass ontstaat tijdens bedrijf | kA-foutstroom | — | hoofdzekering ≥ 9,6 kA DC (fabrikantgegevens) | SF-4 | TS-PROT-08, ADR-0004 |
| S-18 | Verkeerde zekering geplaatst (bijv. ANL bij vervanging) | SF-4 te zwak | — | label met type en afschakelvermogen bij de houder; restrisico | SF-4 | — |
| S-19 | Patchen met gesloten scheider | aanraakspanning ≤ 16 V; vonk/boog bij een geladen HiCap | hulpcontact scheider (als aanwezig) | bedieningsvoorschrift; testprofiel vraagt "scheider open" vóór patchwijziging | — | TS-MSP-09 (analoog) |
| S-20 | Bronklasse verkeerd opgegeven in het testprofiel | een geweigerde combinatie kan doorgaan | "stroom terwijl uit" in de LC200 die de stroom door zijn FET-tak voert (een vastgelopen LOAD-cel); **een BYPASS-module ziet niets** (shunt in de FET-tak); CH11 | voorzienbaar verkeerd gebruik; SFA-001 tweede laag | SF-2 | SFA-001 |
| S-21 | PC-verbinding weg tijdens een test | geen UI | MCB ziet geen host | hostverlies = verlopen sessie: afbreken, geen automatische hervatting; profiel draait op de MCB (N-3) | SF-1 | firmware |
| S-22 | Registry/flash van de MCB corrupt | posities ↔ serienummers verkeerd | CRC; TS-ID-08 (leidend) | armen geweigerd. De topologietest herkent de volgorde binnen een string niet (TS-VER-04), dus geen vangrail voor verwisseling | SF-2 | `identity.py`-patroon, proto |
| S-23 | Failsafe-bias ontbreekt of dubbel (JP302/JP303 verkeerd) | onbepaalde ruststand → CRC-fouten | discovery/CRC | bias op de MCB, op alle modules open (N-4) | — | L-13 |
| S-24 | Ventilator stopt | warmere weerstanden/FET's | NTC's in de modules → T-15 derating/inhibit | ventilatorzekering; optioneel tacho | SF-5 | TS-THERM-06 |
| S-25 | Connector tussen MCB en CH11-print los | geen IMD_OK, geen meting | actief-hoog → interlock "niet ok" | gecodeerde connector, vergrendeling | SF-3 | M-9 |
| S-26 | Heartbeat komt terug terwijl een gevoede, stilgevallen module `GATE_CMD` hoog houdt | de module gaat weer aan met het oude commando (`GATE_EN = HB_OK & UVLO_OK & GATE_CMD`, U503; FAULT zit er niet in) | geen antwoord/bevestiging van die module | herstel pas na verse bevestiging "uit" van iedere bereikbare module op elke arm (ook RLC-cellen); anders power cycle 24 V; geen automatische hervatting; eis LC200-firmware: HB_OK weg → `GATE_CMD` laag tot een nieuw commando (HW-017 §4.2) | SF-1 | herstelproef proto (NEEDS-MEASUREMENT) |
| S-27 | 10P1S LOAD: Q101 D-S kort, beide gates laag (netten `lc200_rc2.boards()`, review PR #4) | stroom A → B via R, Q101 en RS101 en de **bodydiode van Q102**; bij omgekeerde polariteit wisselen Q101 en Q102 van rol (`msp.stage_conducts((False, False), (SHORT, OK), +1)` = `body-diode`). Met de HiCap: puls van minuten (τ = 120 s), diode-energie ≤ VF·C·V₀ (≤ 2 880 C bij 14,4 V) | RS101 ziet de stroom: lokaal "stroom terwijl uit"; CH11 ≠ 0 | N-1 op het hele pad: de diode en RS101 zijn voor dit profiel niet gekwalificeerd → *open*. Thermisch verloop van de diode `P(t) = I(t)·VF(I,T)` met de datasheetkrommen (VERIFY) | — | `test_body_diode_energy_bound_is_charge_times_vf`, NEEDS-MEASUREMENT (O-61) |
| S-28 | D101 (SMCJ26CA, `RES_LO`–`PWR_B`) kort; faalwijze al in SFA-001 onder overspanning | de LOAD-weerstanden blijven in het pad, **beide FET's en RS101 vallen erbuiten** | **lokaal niets** (RS101 nul); alleen de onafhankelijke CH11-stroom. Een sommatiekern ziet bij normale retour geen verschil | CH11-stroom bij **elk** commando tegen de verwachting (ook bij alles uit); afwijking → stop + melding; N-1 op het hele pad (D101-kortsluitgedrag, koper `RES_LO`–`PWR_B`) → *open* | SF-2 | `test_resistor_verdict_is_not_a_path_verdict`, NEEDS-MEASUREMENT (O-61) |
| S-29 | Arm C (RLC-cellen): uitval, onbekende bezetting of een elfde/twaalfde module met een oud commando | derde heartbeat loopt door, of een RLC-cel gaat bij herstel aan | timeouts per arm; bevestigingsronde | HC-1 op alle armen; herstel pas na verse uitbevestiging van iedere bereikbare module, per (arm, adres); verwachte armen uit de configuratie, een ontbrekende of onbekende arm blijft uit (CA-69); maskers en R3 nooit op CAP/IND (`command_mask`) | SF-1 | `test_heartbeat_restore_needs_every_reachable_module`, `test_heartbeat_restore_compares_against_the_configured_arms`, `test_masks_and_r3_never_switch_reactive_cells` |
| S-30 | CAP-cel geladen na afschakelen, reset of handmatige patch | inschakelpiek bij sluiten; restlading bij patchen terwijl V5 nul is | de LC200 van de cel meet V_C en de stap V_DA − V_B | sluiten alleen na geldige meting met begrensd pad; padweerstand en stroomgrens eindig en positief (CA-70); passieve ontlaadweerstand; patchen pas onder de veilige grens | SF-2 | `test_cap_close_needs_a_valid_measured_step`, proto |
| S-31 | Lek DUT → geaarde BNC-mantel, of een BNC die CHASSIS aardt | eerste fout naar PE onzichtbaar voor de IMD (die meet tegen CHASSIS) | alleen als er een pad naar CHASSIS ontstaat; LEM bij stroom | alle BNC's geïsoleerd in het paneel; massanetten apart; IMD-proef met scope en een bekende lekweerstand | SF-3 | NEEDS-MEASUREMENT (O-66) |
| S-32 | Blindstroom in RLC-bedrijf boven de koelgrens | aanvoer en takken dragen meer dan 41,8 A RMS zonder extra warmte in de weerstanden | S1 en de shunts van de RLC-cellen | profiel begrenst RMS en piek van S1 en elke tak | SF-5 | `test_review4_examples` |
| S-33 | RS-485-rustspanning te laag door een derde afsluiting (arm C) | onbepaalde ruststand, CRC-fouten | discovery/CRC | elk segment twee afsluitingen (O-67) | — | `test_third_arm_breaks_the_failsafe_bias`, proto |

## 3. Bevindingen

1. **Zonder MSP heeft het systeem geen centrale elektronische afschakeling.** SF-4 is alleen de zekering. "Alle gates
   uit" is niet "veilig vóór menselijke interventie": in BYPASS en bij een vastgeleidende LOAD blijven paden geleiden
   (S-16, S-27, S-28). Voorstel N-1: per pad en bron toetsen met dezelfde regel als `single_cell_string_verdict`, en
   daarna het hele pad: een gekwalificeerde weerstand maakt een pad met een ongekwalificeerde diode of TVS niet veilig; onbewezen
   combinaties weigeren, tot de MSP er is. Dit is het belangrijkste argument vóór D-01 "ja" in een volgende fase.
2. **S-1 is nieuw en niet gedekt door TS-PROT-11.** Een hoofdlus is geen bewijs dat de bewaking leeft. Programma-
   verloopcontrole kost geen hardware. Voorstel voor een requirement in de requirementsfase.
3. **De heartbeatketen is robuust tegen een statisch signaal aan de ontvanger** (S-3, S-25), omdat de LC200 flanken
   nodig heeft. Uitzondering: een vast "ok" vóór de AND (S-4) laat de heartbeat juist door. Het restrisico zit in
   fouten die flanken maken (S-5, S-6, L-6/L-7); de foutisolatie tussen de armen is niet bewezen. Daarom de kabelregel
   (HEARTBEAT naast SYS_GND) en de proef van HW-010 §7 op beide armen met verkeer.
4. **CH11 is één punt voor twee armchecks** (T-8 en T-11) en, met de IMD op hetzelfde domein, ook voor SF-3. De eerste
   versie van deze SFMEA claimde dat de topologietest een dode CH11 vindt. **Dat klopte niet** (review PR #4): de
   vergelijker keek niet naar de spanning en de auto-zero verborg een stroomoffset. Het model vergelijkt nu U én I per
   masker en controleert eerst nulpunt, geldigheid en volledigheid. Kleine fouten binnen het venster en het bereik van
   400 A blijven restrisico.
5. **Common cause via de 24 V** (S-8): één verkeerd ingestelde voeding raakt alle modules. Detectie kan, bescherming
   kost een TVS + zekering per arm (componentfase).
6. **Herstel na een stop (S-26)** is een eigen toestand: de gedeelde heartbeat terugzetten kan een oud commando in
   een stilgevallen module opnieuw doorlaten. Opgelost in de controllerregels (bevestigingsronde, power cycle), niet in
   de RC2-hardware.
7. **Restrisico's die blijven en zo benoemd worden:** S-18 (verkeerde zekering), S-19 (patchen onder spanning), S-20
   (bronklasse verkeerd). Ook de LC200 RC2 is nog niet gebouwd: de controller wordt ontworpen tegen een interface die
   alleen op papier bestaat (O-53, SATA-pinout).
8. **Een korte D101 (S-28) ziet alleen CH11** (derde review PR #4): de stroom loopt buiten beide FET's en RS101 om.
   CH11 is daarmee ook de enige detectie van dit pad: CH11-stroom bij elk commando tegen de verwachting, ook bij alles
   uit. De bodydiode-route (S-27) ziet RS101 wel. Voor O-33 telt het hele pad, niet alleen de weerstand.
9. **Route (b) van O-33 ("alle gezonde cellen aan") krijgt geen veiligheidskrediet.** Bij gelijke klemspanning blijft
   het beginvermogen per weerstand gelijk (`test_o33_ten_cells_do_not_lower_the_initial_power`); de andere cellen
   verkorten de puls pas zodra ze geleiden. Na een HC-1-stop of met een geblokkeerde interlock is inschakelen niet
   beschikbaar, en (b) heft een stop nooit op. Een profielnaam bewijst niet dat er geen accu of lader aan hangt.
10. **De energie na STOP bij één blijvend geleidende tak (AUDIT-002 A2-03, ideaal ohms, 200 F):**

    | Scenario | Energie per weerstand van de fouttak |
    |---|---|
    | tien takken delen tot nul, 14,4 V | 1 037 J |
    | negen gezonde takken stoppen bij 9 V | 4 682 J (632 J gedeeld + 4 050 J alleen) |
    | fouttak vanaf het begin alleen, 14,4 V | 10 368 J |
    | idem, 16 V | 12 800 J |

    Bij 9 V zit er nog 8 100 J in de bank. **Conclusie: zonder onafhankelijke onderbreking moet één gemonteerd paar
    (plus bij S-27 de bodydiode, shunt en het koper) de volledige restenergie verdragen.** R3 en de reactietijd van de
    bediener krijgen geen krediet; ook aansluiten met een latente fout en uitval van AUX tellen mee. Het profiel
    HiCap × 10P1S blijft dicht (O-33) tot er een pulsrating van het gemonteerde paar is, of tot Vincent een
    aantoonbaar begrensd profiel of een onafhankelijke onderbreking kiest (D-01). Test:
    `test_o33_energy_after_stop_with_one_stuck_branch`.
11. **Lokaal toegestaan is niet thermisch toegestaan (A2-03, S-16).** Een vastgeleidende LOAD met een BYPASS op
    12,6 V geeft 66,15 W per paar, samen 132,3 W op hetzelfde koellichaam (77–100 W). Het profiel toetst daarom ook
    de som op het koellichaam (`shared_sink_ok`, `test_two_healthy_pairs_can_overload_the_shared_heatsink`).

## 4. Wat deze SFMEA niet dekt
- Kansen en diagnosedekking in cijfers (geen data).
- De MSP-route (zie FMEA-001 M-1…M-20 als D-01 later "ja" wordt).
- Firmware op detailniveau (protocol HC-2): volgt bij het firmware-ontwerp.
- Meervoudige fouten, behalve waar een eerste fout latent kan blijven (S-4, S-14).
