# SFMEA-001 — Systeem-FMEA hoofdcontroller en centrale keten (16-12-2026)

**Status: VOORSTEL, modelniveau.** Architectuur: HW-017 (route A, zonder MSP). Zelfde opzet als FMEA-001: **geen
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
| S-1 | MCU-hoofdlus draait, maar een bewakingstaak hangt (bijv. wacht op CH11) | heartbeat loopt door terwijl een bewaking stilstaat | — zonder maatregel | toggle alleen na het vinkje van elke taak (programmaverloopcontrole) + interne window-watchdog (HW-017 §4.2) | SF-1 | firmwaretest, fault-injectie proto |
| S-2 | MCU hangt helemaal / reset / brown-out | heartbeat stopt → alle cellen uit | LC200 HB_OK | pull-down op HB_SW; GPIO bij reset hoogohmig | SF-1 | TS-PROT-09/11, proto |
| S-3 | AND-poort of buffer vast hoog/laag | statisch niveau → cellen uit | geen antwoord-/statusverlies; interlocktest | ladingspomp in de LC200 (statisch = uit) | SF-1, SF-3 | ADR-0004 #6, `test_heartbeat_loss…` |
| S-4 | Interlock vast "ok" (logica kort naar hoog) | SF-3 vervalt latent | interlocktest vóór het armen (elke ingang één keer geforceerd) | FMEA-001 M-10 | SF-3 | proto |
| S-5 | Heartbeat-uitgang oscilleert zelf (fout in de buffer, koppeling) | heartbeat zonder software | — | dicht bij de bron gaten; HEARTBEAT naast SYS_GND in de kabel; MCU leest de arm terug (DNP-optie) | SF-1 | L-6, kwalificatieproef HB (HW-010 §7) |
| S-6 | Heartbeatader van één arm kort naar A/B/SYS_GND | die arm: HB_OK valt af (veilig); andere arm werkt | communicatie- en statusverlies op die arm → HC-1: afbreken, beide armen stoppen | aparte buffer + R_out per arm (`test_heartbeat_series_resistor_budget`) | SF-1 | L-7, proto |
| S-7 | RS-485 dood (master vast zendend, module vast dominant, kabel open) | geen commando's | timeouts | HC-1: actieve test afbreken, beide heartbeats stoppen | SF-1 | L-15, proto |
| S-8 | 24 V te hoog (> 26,4 V) | alle tien PS401's tegelijk buiten bereik: **common cause** | AUX-meting MCB → armen geweigerd, heartbeat stop | gestabiliseerde voeding ingesteld 24,0 ± 0,5 V; voorstel TVS + zekering per arm | SF-2 | HW-010 §10, proto |
| S-9 | 24 V weg of te laag | LC200 UVLO → uit; MCB brown-out | AUX-meting | default-off overal | SF-1 | TS-SYS-04 |
| S-10 | Kortsluiting in één SATA-arm (24 V ↔ SYS_GND) | arm valt uit → 5 modules uit | zekering per arm; communicatieverlies → HC-1 | zekering per arm (HW-017 §4.4) | SF-1 | proto |
| S-11 | CH11-stroom verkeerd: offset of versterkingsfout | verkeerde balanscontrole (T-14), verkeerde CH11-referentie | **laag bereik:** topologietest faalt bij een grove fout. **Hoog bereik:** alleen plausibiliteit Σ P / KVL | kalibratie; T-8 als functionele zelftest; plausibiliteit | SF-2 | `test_ch11_…`, proto |
| S-12 | CH11-spanning leest te laag (deler open, ADC-fout) | **T-11 keurt een te hoge bron goed** | topologietest verwacht ≈ 5 V → faalt bij 0 V of grote fout; kleine fout niet | arm-check alleen na geslaagde topologietest in dezelfde sessie; tweede spanningsbron ter vergelijking: LC200 V_A–V_B van de open cel (single-open) | SF-2, SF-6 | ADR-0010, proto |
| S-13 | Geïsoleerde voeding of link van de CH11-print weg | geen CH11 en geen IMD | link-timeout; IMD_OK laag (actief-hoog) | armen geweigerd; tijdens test: afbreken | SF-2, SF-3 | proto |
| S-14 | IMD-brug defect (open of verloopt) | eerste framefout onzichtbaar (latent) | IMD-zelftest met bekende testweerstand bij elk armen | TS-SAFE-09 | SF-3 | M-15, proto |
| S-15 | IMD meet niet met scheider open (geen DUT-spanning) | pre-arm isolatietest onbetrouwbaar | — | actieve meetspanning of meten na sluiten scheider vóór de cellen aan (ontwerpkeuze CH11-schema) | SF-3 | O (HW-017 §5) |
| S-16 | Lokale fout in BYPASS | R ingevoegd, kring loopt door (tot 449 W in R) tot een mens de scheider opent | CH11-stroom ≠ 0 na "alles uit" | **N-1:** BYPASS alleen met energiebegrensde bron tot de MSP | — (geen centrale afschakeling) | L-14, `test_config_modes` |
| S-17 | Externe bypass ontstaat tijdens bedrijf | kA-foutstroom | — | hoofdzekering ≥ 9,6 kA DC (fabrikantgegevens) | SF-4 | TS-PROT-08, ADR-0004 |
| S-18 | Verkeerde zekering geplaatst (bijv. ANL bij vervanging) | SF-4 te zwak | — | label met type en afschakelvermogen bij de houder; restrisico | SF-4 | — |
| S-19 | Patchen met gesloten scheider | aanraakspanning ≤ 16 V; vonk/boog bij een geladen HiCap | hulpcontact scheider (als aanwezig) | bedieningsvoorschrift; testprofiel vraagt "scheider open" vóór patchwijziging | — | TS-MSP-09 (analoog) |
| S-20 | Bronklasse verkeerd opgegeven in het testprofiel | 10P1S + accu kan doorgaan | hardwaredetectie "stroom terwijl uit" (LC200) + zoemer | voorzienbaar verkeerd gebruik; SFA-001 tweede laag | SF-2 | SFA-001 |
| S-21 | PC-verbinding weg tijdens een test | geen UI | MCB ziet geen host | afbreken (voorstel N-3); profiel draait op de MCB, nooit op de PC | SF-1 | firmware |
| S-22 | Registry/flash van de MCB corrupt | posities ↔ serienummers verkeerd | CRC; plausibiliteit T-4 | armen geweigerd; topologietest vangt verwisseling | SF-2 | `identity.py`-patroon, proto |
| S-23 | Failsafe-bias ontbreekt of dubbel (JP302/JP303 verkeerd) | onbepaalde ruststand → CRC-fouten | discovery/CRC | bias op de MCB, op alle modules open (N-4) | — | L-13 |
| S-24 | Ventilator stopt | warmere weerstanden/FET's | NTC's in de modules → T-15 derating/inhibit | ventilatorzekering; optioneel tacho | SF-5 | TS-THERM-06 |
| S-25 | Connector tussen MCB en CH11-print los | geen IMD_OK, geen meting | actief-hoog → interlock "niet ok" | gecodeerde connector, vergrendeling | SF-3 | M-9 |

## 3. Bevindingen

1. **Zonder MSP heeft het systeem geen centrale elektronische afschakeling.** SF-4 is alleen de zekering, en een fout
   in BYPASS (S-16) leunt op menselijke reactie voor bronnen zonder energiegrens. Dat botst met TS-SAFE-05. Voorstel
   N-1 (bedrijfsbeperking) totdat de MSP er is. Dit is het belangrijkste argument vóór D-01 "ja" in een volgende fase.
2. **S-1 is nieuw en niet gedekt door TS-PROT-11.** Een hoofdlus is geen bewijs dat de bewaking leeft. Programma-
   verloopcontrole kost geen hardware. Voorstel voor een requirement in de requirementsfase.
3. **De heartbeatketen is robuust tegen statische fouten** (S-3, S-6, S-25), omdat de LC200 flanken nodig heeft. Het
   restrisico zit in fouten die zelf flanken maken (S-5, L-6). Daarom de kabelregel (HEARTBEAT naast SYS_GND) en de
   kwalificatieproef van HW-010 §7.
4. **CH11 is één punt voor twee armchecks** (T-8 en T-11) en, met de IMD op hetzelfde domein, ook voor SF-3. De
   topologietest werkt als functionele zelftest voor grove fouten (S-11, S-12). Kleine fouten in de spanningsmeting
   blijven een restrisico voor de overspanningscontrole. Voorstel: vergelijken met de open-klemspanning die de LC200
   bij single-open meet.
5. **Common cause via de 24 V** (S-8): één verkeerd ingestelde voeding raakt alle modules. Detectie kan, bescherming
   kost een TVS + zekering per arm (componentfase).
6. **Restrisico's die blijven en zo benoemd worden:** S-18 (verkeerde zekering), S-19 (patchen onder spanning), S-20
   (bronklasse verkeerd). Ook de LC200 RC2 is nog niet gebouwd: de controller wordt ontworpen tegen een interface die
   alleen op papier bestaat (O-53, SATA-pinout).

## 4. Wat deze SFMEA niet dekt
- Kansen en diagnosedekking in cijfers (geen data).
- De MSP-route (zie FMEA-001 M-1…M-20 als D-01 later "ja" wordt).
- Firmware op detailniveau (protocol HC-2): volgt bij het firmware-ontwerp.
- Meervoudige fouten, behalve waar een eerste fout latent kan blijven (S-4, S-14).
