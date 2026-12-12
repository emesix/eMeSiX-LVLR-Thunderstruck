# Register corrigerende acties

Status: **OPEN**, **IMPLEMENTED** (in ontwerp, docs of model), **VERIFIED** (aangetoond met de juiste
bewijsklasse), **CLOSED** (geverifieerd en geaccepteerd). Een Python-test bewijst alleen het model of
softwaregedrag. Hardware blijft OPEN of IMPLEMENTED totdat er fysiek meetbewijs is (CDR-001).

| CA | Bron | Bevinding | Actie | Bewijs | Status |
|---|---|---|---|---|---|
| CA-01 | review 09-12 | synchronisatie tussen cellen nodig | TS-MEAS-05, ADR-0003 | — (methode open, O-04) | IMPLEMENTED (requirement) |
| CA-02 | review 09-12 | ADC-resolutie onvoldoende voor RDS(on) | grof/fijn V_DS-pad gesplitst | `test_coarse_vds…`, `test_fine_vds…` | IMPLEMENTED (model) |
| CA-03 | review 09-12, CDR F-09 | topologiedetectie niet sluitend | ADR-0005, ADR-0010, Monte Carlo | `test_topology*.py`, `test_verification.py` | IMPLEMENTED (model) |
| CA-04 | review 09-12, CDR F-03 | 5–10 µs geen overlevingsgarantie; bypass niet af te schakelen door de cel | volledige keten + centrale beveiliging | `test_latency…`; zekering niet gekozen | OPEN |
| CA-05 | review 09-12, CDR F-02 | 826 A geen worstcase | koude minimale padweerstand, externe bypass | `test_worst_case…`, `test_external_bypass…` | IMPLEMENTED (model) |
| CA-06 | review 09-12 | fijn V_DS: resolutie ≠ nauwkeurigheid | optioneel / DNP | ADR-0007 §8 | IMPLEMENTED |
| CA-07 | review 09-12, CDR F-12 | externe weerstanden + bouten | LC200-cartridge, universele schakelaar | ADR-0007, ADR-0009 | IMPLEMENTED (architectuur) |
| CA-08 | review 09-12, CDR F-06 | 5 V AUX schaalt niet | 5 V vervalt; 24 V besloten (O-13), 12 V alternatieve BOM | `test_5v…`, `test_24v…`, `test_aux_24v_is_selected`, componentonderzoek | IMPLEMENTED (model) |
| CA-09 | review 09-12 | positie-token te complex | serienummers bij provisioning | ADR-0008, `test_identity.py` | IMPLEMENTED (model) |
| CA-10 | CDR F-01 | Σ I_cel ↔ CH11 fout in serie (stond zo in TS-MEAS-05) | topologieafhankelijke KCL/KVL/vermogen | `test_balance.py` | IMPLEMENTED (model) |
| CA-11 | review 09-12 | claim "dubbele UID's gedetecteerd" te sterk | gecorrigeerd: niet gegarandeerd; nonce (probabilistisch) + vangrail via configuratie | `test_identical_uids…`, `test_duplicate_detection_with_capture…` | IMPLEMENTED (model) |
| CA-12 | review 09-12 | 2 × 3 A pinnen: model/tekst inconsistent | stroomverdeling (0,65) + derating (0,8) expliciet: ~3,7 A | `test_parallel_pins_are_not…` | IMPLEMENTED (model); pinrating VERIFY |
| CA-13 | CDR F-04 | thermische envelope ontbreekt | TS-THERM-05 | — | OPEN |
| CA-14 | CDR F-05 | verbindingen niet gekwalificeerd | TS-LC-08, ADR-0009 | — | OPEN |
| CA-15 | CDR F-06 | integriteit hulpvoeding | TS-ISO-04; bevindingen componentonderzoek | — | OPEN |
| CA-16 | CDR F-07 | meetonzekerheid | stroombudget; U/R/P/E nog te doen | `test_uncertainty.py` | OPEN (deels) |
| CA-17 | CDR F-08 | bipolaire U-meting | TS-MEAS-07 | — | OPEN |
| CA-18 | CDR F-10 | failsafe, brown-out, deterministische steps | TS-PROT-09/10 | — | OPEN |
| CA-19 | CDR F-13 | kosten niet gevalideerd | componentonderzoek, offerte nodig | `docs/components/research-2026-12-09.md` | OPEN |
| CA-20 | review 09-12 | PCB hardcoded op 0,6 Ω / 200 W | universele schakelaar, belasting als parameter | ADR-0009, `test_switch_platform.py` | IMPLEMENTED (model) |
| CA-21 | CDR F-11 | één temperatuursensor onvoldoende | 2 NTC + optionele MOSFET-NTC, plausibiliteit | TS-THERM-01…04 | IMPLEMENTED (requirements) |
| CA-22 | CDR F-14 | hardware kan toekomstige firmware onbedoeld uitsluiten | capability review vóór de freeze | — | OPEN |
| CA-23 | AUDIT-001 #5 | verouderde en tegenstrijdige documentatie (5 V/B0512S, "extern", oude notatie, V_DS-minimum en componentkeuze vermengd) | gecorrigeerd | diff van deze commit | IMPLEMENTED |
| CA-24 | AUDIT-001 #3 | gedeelde isolatie op het koellichaam | SFA-001, TS-SAFE-* | `test_safety.py` (model) | IMPLEMENTED (model); hardware OPEN |
| CA-25 | REVIEW-002 C1 | kortgesloten FET; conclusie over de contactor voorbarig | SFA-001: seriepartner, echte bronnen, TS-SAFE-11 (RISK ACCEPTED vervangen door CA-29) | `test_safety.py` (model) | IMPLEMENTED (model) |
| CA-26 | REVIEW-002 C2 | fout van de thermal pad, zekeringplaatsing | SFA-001 A/M/B, O-28, TS-SAFE-07 afgezwakt | `test_safety.py` | IMPLEMENTED (model) |
| CA-27 | REVIEW-002 M2 | `fuse_ok` nominaal, `peak_current` warm | worstcase/bypass, koude τ | `test_fuse_breaking_capacity_check`, `test_worst_case…` | IMPLEMENTED |
| CA-28 | REVIEW-002 M3/M5/M6/M7 | thermiek/FET-puls, budget, offsets, failsafe | zie REVIEW-002 | tests in REVIEW-002 | IMPLEMENTED (model) / OPEN |
| CA-29 | HDA-001 HDA-04 | TS-SAFE-05 en TS-SAFE-11 tegenstrijdig (accu + 10P1S leunde op de gebruiker); claim "HiCap binnen het pulsdoel" onderbouwd noch juist | bronafhankelijke bedrijfsbeperking: accu niet in 10P1S, labvoeding toegelaten, HiCap OPEN (O-33) | `test_single_cell_strings_are_source_dependent`, `test_hicap_into_one_stuck_cell…` | IMPLEMENTED (model); O-33 OPEN |
| CA-30 | HDA-001 HDA-05 | HiCap ontbrak in de foutstroomanalyse | `CapacitorSource` (ESR ASSUME, lus-R, L, eindige energie); afschakelvermogen ≥ 9,6 kA tot de ESR gemeten is | `test_hicap_fault_current…`, `test_hicap_is_a_stiff_source…`, `test_central_breaking_capacity…` | IMPLEMENTED (model); ESR OPEN (O-32) |
| CA-31 | HDA-001 HDA-06 | DC, RMS en piek niet onderscheiden; TVS-grootheden vermengd; 24 V-lader als DUT | drie armcriteria; stand-off/breakdown/clamp apart; lader uitgesloten | `test_arm_check…`, `test_tvs_regions…` | IMPLEMENTED (model); V_RWM/V_BR VERIFY |
| CA-32 | HDA-001 docs | O-13 besloten maar als OPEN vermeld | 24 V doorgevoerd in requirements, ADR-0002/0007/0009, BOM, freeze-criteria | diff van deze commit | IMPLEMENTED |

Volledige koppeling van CDR-001: `docs/reviews/CDR-001.md`.
