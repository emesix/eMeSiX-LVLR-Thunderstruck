# Requirements — Thunderstruck V0.1

Status: **U** = gebruikersbesluit, **P** = voorstel/ontwerpdoel, **O** = open. Toets: de pytest-test of
de prototypeproef die de requirement aantoont. "Proto" betekent dat er alleen bewijs kan komen uit een meting
aan hardware.

## Systeem

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-SYS-01 | U | 10 identieke, galvanisch zwevende smart load cells, elk met 2 × 1,2 Ω / 100 W extern (0,6 Ω). | `test_nominal_currents_match_requirements` |
| TS-SYS-02 | U | Handmatig 4 mm-patchpanel voor serie/parallel. Er is geen gemeenschappelijke referentie tussen cellen. | ADR-0002, proto |
| TS-SYS-03 | U | CH11: onafhankelijke referentiemeting van de totale DUT-stroom (doel ±400 A piek) en -spanning, met een eigen geïsoleerd meetdomein. | ADR-0006 (open) |
| TS-SYS-04 | U | Hardwarematig default-off: zonder voeding, heartbeat of firmware zijn beide FETs uit. | proto |
| TS-SYS-05 | U | Mains is uitgesloten in V0.1. Bereik: 0–16 V DC (beide polariteiten) en 0–16 V RMS AC. | — |
| TS-SYS-06 | P | Kostendoel: €8–12 aan componenten + PCB per cel en < €100 voor alle elektronica. Assemblagekosten bij 2/10/20 stuks nog bepalen. | O-07 |

## Vermogen

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PWR-01 | U | Nominaal 26,7 A DC en 37,7 A AC-piek per cel. Stroommeetbereik minimaal ±50 A. | `test_nominal_currents…`, `test_current_lsb_and_range` |
| TS-PWR-02 | U | Back-to-back N-MOSFETs met common source; blokkeren in beide richtingen als ze uit zijn. **RDS(on) ≤ 4 mΩ per MOSFET bij bedrijfstemperatuur** (ontwerpdoel). | `test_losses_at_4_mohm_per_mosfet` |
| TS-PWR-03 | P | Het continue thermische plafond wordt bepaald door de weerstanden (2 × 100 W → 18,3 A). Bij 26,7 A is het een pulsbelasting. De continue rating volgt pas na karakterisering van het GoodWe-koellichaam. | `test_resistor_bank_is_the_continuous…`, proto |
| TS-PWR-04 | P | De weerstand van schakelaar en shunt (~1,4 % van de cel) wordt niet als fout behandeld: de cel meet haar eigen R. | `test_insertion_resistance…` |
| TS-PWR-05 | P | V_DS-klasse ≥ 60 V, onderbouwd met de transiëntanalyse (TVS-clamp + overshoot). | `test_clamp_energy…`, `test_drain_overshoot…` |

## Meten

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-MEAS-01 | U | Vierpolige Kelvin-shunt van 0,5 mΩ tussen S1 en S2, uitsluitend differentieel gemeten (INA181A2, gain 50). | ADR-0002 |
| TS-MEAS-02 | U | Gebufferde referentie op 1,65 V voor bidirectionele meting. | `test_ina181a2_transfer_table` |
| TS-MEAS-03 | P | Interne 12-bit ADC van een STM32: 32,2 mA/LSB, nominaal bereik ±62 A (uitgangsswing nog verifiëren). | `test_current_lsb_and_range` |
| TS-MEAS-04 | U | Lokale bipolaire spanningsmeting V_A–V_B, stroom, temperatuur en energie. Bij AC wordt P berekend uit gesynchroniseerde U/I-samples. | proto |
| TS-MEAS-05 | U | Alle 11 kanalen worden gesynchroniseerd gesampled voor dynamische plausibiliteitscontrole (Σ I_cel ↔ I_CH11). | ADR-0003 |
| TS-MEAS-06 | U | Een cel die 26 A schakelt, mag in een naburige cel geen meetfout van meer dan 1 LSB-klasse (~50 mA) veroorzaken. | proto (crosstalktest) |

## Diagnose

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-DIAG-01 | P | Detectie van een vastzittende FET, een open weerstand en een afwijkende contactweerstand (via de gemeten R). | proto |
| TS-DIAG-02 | U | Grof V_DS-pad (±30 V): alleen defectdetectie. Bij 20 A is de resolutie 0,73 mΩ/LSB. | `test_coarse_vds_path…` |
| TS-DIAG-03 | P | Fijn V_DS-pad (±200 mV, geclampt): degradatiemeting. Resolutie 4,9 µΩ/LSB bij 20 A; offset en drift domineren. | `test_fine_vds_path…` |
| TS-DIAG-TOPO-01 | U | Topologievalidatie met de RD6006, stroombegrensd (5 V / 3 A), vóór het armen. | ADR-0005 |
| TS-DIAG-TOPO-02 | P | Standaard met 22 maskers (alles uit, alles aan, 10 × één aan, 10 × alles-behalve-één). Alle 1024 maskers zijn beschikbaar als uitgebreide test. | `test_structured_mask_family_size`, `test_n10_single_patch_errors…` |
| TS-DIAG-TOPO-03 | P | Ononderscheidbare klassen zijn gedocumenteerd: serievolgorde (elektrisch irrelevant) en bypass-draad ≡ niet-aangesloten cel. | `test_series_order…`, `test_bypass_wire…` |

## Beveiliging

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PROT-01 | U | Bidirectionele hardware-window-comparator met een vergrendelde shutdown, onafhankelijk van de firmware. | proto |
| TS-PROT-02 | U | De volledige uitschakelketen is doorgerekend (versterker, comparator, latch, driver, gate-ontlading). Het snelle pad zit vóór het anti-aliasfilter. | `test_latency_converts_into_peak_current` |
| TS-PROT-03 | U | Bidirectionele TVS over drain–drain, gedimensioneerd op pulsenergie. | `test_clamp_energy_and_time` |
| TS-PROT-04 | U | Drain-overshoot inclusief parasitaire L tussen TVS en FET. | `test_drain_overshoot…` |
| TS-PROT-05 | U | Zekering per kanaal op DC-afschakelvermogen ≥ 1,5 × de beschikbare kortsluitstroom, plus centrale bronbeveiliging. | `test_fuse_breaking_capacity_check`, `test_available_short…` |
| TS-PROT-06 | U | Aparte gateweerstanden: langzaam aan, snel uit. | `test_gate_turnoff_time` |
| TS-PROT-07 | U | Hardware-heartbeat: EN als pulstrein via de isolator; valt die weg, dan gaat de cel uit. | proto |
| TS-PROT-08 | U | Een patchkabel die een complete cel overbrugt, kan die cel niet afschakelen. Daarvoor is centrale bronbeveiliging nodig (CH11-pad). | ADR-0004 |

## Isolatie en massa

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-ISO-01 | U | Eén geïsoleerde DC/DC per cel (B0512S-1W-klasse, 5 → 12 V), gefilterde secundaire rails. CH11 krijgt een eigen domein. | ADR-0002, proto |
| TS-ISO-02 | U | Expliciete massanetten. Geïsoleerde domeinen van verschillende cellen worden nooit verbonden. Het koellichaam is geen referentie. | KiCad ERC + review |
| TS-ISO-03 | U | Retourstroom van de gate driver loopt niet door het analoge retourpad. | layoutreview, proto |
