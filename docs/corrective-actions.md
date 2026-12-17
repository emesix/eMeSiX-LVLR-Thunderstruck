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
| CA-33 | HDA-002 HDA2-01 | FET-koelpad alleen PCB-koper | DNP-thermische interface reserveren; R102 als tuningpart | HW-004 §4, O-43 | IMPLEMENTED (docs, layout: B.Mask-vensters onder Q101/Q102, `test_ca33_bottom_mask_windows…`, HW-007 13-12); VERIFY met IR-meting op het prototype |
| CA-34 | HDA-002 HDA2-02 | knooppuntdelers buiten de abs. max. van de TLV9064 | **afgewezen**: de voetnoot staat stroombegrensd overdrive ≤ 10 mA toe (SBOS839N); wel de spanningsvastheid 0603 (O-41) | `test_node_divider_overdrive…` | IMPLEMENTED (model) |
| CA-35 | HDA-002 HDA2-03 | primaire LDO thermisch (108 K) | 4 × 100 Ω als baseline; 3V3_SYS meten (O-42) | `test_primary_ldo_dissipation_rev_a_4x100`, `test_primary_ldo_chain_in_schematic_matches_model` | IMPLEMENTED (model, schema, layout 13-12) |
| CA-36 | HDA-002 HDA2-04 | 42 V-clamp als waarheid in de test | `ClampPoint`, test hernoemd, strikte xfail (O-39) | `test_datasheet_clamp_point…`, xfail | IMPLEMENTED (model); TVS OPEN |
| CA-37 | HDA-002 HDA2-05 | trip alleen nominaal | `trip_current_bounds()` incl. offsets van VREF-buffer en comparator | `test_trip_window_tolerance_corners`, `test_survivability…` | IMPLEMENTED (model) |
| CA-38 | HDA-002 HDA2-06 | 10P1S-SFC leunt op het bronprofiel | geherformuleerd als operationele beheersmaatregel; hardwaresluiting via MSP (voorstel ADR-0011) | HDA-002.md | IMPLEMENTED (docs) |
| CA-39 | HDA-002 HDA2-08 | O-23 te sterk; testnaam TS-PROT-03 | O-23 herschreven; test hernoemd | diff | IMPLEMENTED |
| CA-40 | HDA-002 HDA2-07 | AUX/RS-485 zonder transientreserve | DNP-footprints | `test_ca40_transient_reservations_are_dnp_and_unspecified` | IMPLEMENTED (schema D302/D303/D402, layout 13-12); part OPEN |
| CA-41 | HDA-002 CI | geen volledige elektrische build | `tools/check_all.sh`; CI-runner open (O-49) | `docs/sync/results/summary.txt` | IMPLEMENTED (lokaal); CI OPEN |
| CA-42 | HDA-002 register | CLOSED alleen na fysiek bewijs | was al de regel | — | IMPLEMENTED |
| CA-43 | SYNC-001 C-05 | "263 A" als ontwerpmaximum | 263 A nominaal; 278 A DC / 393 A piek dimensionerend | `test_263_a_is_the_nominal…` | IMPLEMENTED (model) |
| CA-44 | SYNC-001 fase 3 | "max. 26,7 A / 37,7 A per cel" is nominaal | 28,0 A DC / 39,6 A piek, over alle configuraties en maskers | `test_no_mask_or_transition…`, `test_cell_bound…` | IMPLEMENTED (model) |
| CA-45 | RA-001 R1 | montagegaten: koper 0,3–0,8 mm van de gatwand, H1/H2 in de barrière | koperloze ring Ø 8 mm op alle lagen; H1/H2 uit de band | `test_no_mounting_hole_in_the_barrier_band` (strikte xfail) | OPEN |
| CA-46 | RA-001 R2 | J103/J105 boven het weerstandslichaam | voorstel B (HW-007 §8) na de proefpas | `test_resistor_wire_pads_are_reachable_beside_the_body` (strikte xfail) | OPEN |
| CA-47 | RA-001 R3 | MCU-pinnen direct op FAULT/UV_DIV/VREF/HB_ISO/HB_OK/UVLO_OK | 10 kΩ in serie | — | OPEN |
| CA-48 | RA-001 R4 | LDO-dissipatie op één werkpunt gerekend | maximum gerekend; grotere weerstanden | `test_primary_ldo_worst_case_is_below_the_tx_current` | IMPLEMENTED (model); schema OPEN |
| CA-49 | RA-001 R6/R8 | RS-485-failsafe 139 mV; RX zweeft tijdens zenden | bias 390 Ω; pull-up RX_SYS | — | OPEN |
| CA-50 | RA-001 R21 (audit ChatGPT) | AUX-maximum niet vastgelegd; PS401 21,6–26,4 V | REQ AUX gereguleerd 24 V ± 10 %; bevestiging Vincent | `test_aux_feed_stays_inside_the_ps401_input_range` | IMPLEMENTED (eis); bevestiging OPEN |
| CA-51 | review PR #4 (ChatGPT) S-11/S-12 | `verification.verify` vergeleek de CH11-spanning niet; de auto-zero verborg een stroomoffset; 0 V, +1 A of NaN gaf een lege foutenlijst | U én I per masker; ruwe nulpuntcontrole vóór de auto-zero; geldigheid en volledigheid | `test_verification_rejects_a_dead_or_offset_ch11` | IMPLEMENTED (model); firmware OPEN |
| CA-52 | review PR #4 HW-017 §6 | 278 A / 393 A (voorbeeld mét MSP) gebruikt zonder MSP | 279,8 A DC / 395,7 A piek zonder MSP; afronding TS-SAFE-10 vastgelegd | `test_bank_current_without_msp` | IMPLEMENTED (model, docs) |
| CA-53 | review PR #4 S-16/S-20/N-1 | "energiebegrensde bron" als criterium; de BYPASS-shunt ziet de stroom van een resterend pad niet | per pad en bron `residual_path_verdict` (regel van `single_cell_string_verdict`); onbewezen combinaties weigeren | `test_stuck_load_in_series_with_bypass`, `test_single_bypass_resistor_across_the_source` | IMPLEMENTED (model); firmware OPEN |
| CA-54 | review PR #4 S-26 | herstel van de gedeelde heartbeat kan een oud `GATE_CMD` in een stilgevallen module opnieuw doorlaten (U503) | herstel pas na verse bevestiging van alle modules; anders power cycle; LC200-firmware: HB_OK weg → `GATE_CMD` laag | herstelproef proto | OPEN |
| CA-55 | review PR #4 S-1 | een draaiende hoofdlus bewijst geen verse bewaking (TS-PROT-11) | toestemming per ronde, verse resultaten per taak binnen deadline, test met bevroren taak | firmwaretest | OPEN |
| CA-56 | review PR #4 S-11/S-12 (eigen fout) | HW-017 §5 "topologietest verwacht ≈ 5 V" | 5 V is de instelling; 10P1S all-on 0,1827 V (CC) | `test_ch11_voltage_is_not_5_v_in_10p1s` | IMPLEMENTED (docs) |
| CA-57 | vervolgreview PR #4 (ChatGPT) CA-51 | een ingekort maskerplan (ontbrekende single-open uit plan én data) gaf een lege foutenlijst | vrijgavepoort `verify_for_release`: all-off eerst, alle 22 precies één keer, één sessie; `verify` blijft deelreeksen accepteren | `test_release_requires_the_full_mask_plan` | IMPLEMENTED (model); firmware OPEN |
| CA-58 | derde review PR #4 (ChatGPT) CA-57 | de sessiecontrole was optioneel: zonder kenmerken of met `[None] * 22` gaf de vrijgavepoort een lege foutenlijst; een complete oude reeks was niet van de actuele te onderscheiden | `verify_for_release` eist het actuele sessiekenmerk van de controller en toetst elk record; negatieve maskertests met geldige kenmerken | `test_release_requires_the_current_session`, `test_release_requires_the_full_mask_plan` | IMPLEMENTED (model) |
| CA-59 | derde review PR #4 S-16/N-1/O-33 | `residual_path_verdict(HICAP, 0.6, e_element_max=25600)` gaf *permitted* op basis van alleen de weerstand; twee enkelfouten (Q101 kort → bodydiode Q102; D101 kort → buiten FET's en RS101) ontbraken | S-27/S-28 in de SFMEA; `residual_path_verdict_full` houdt een pad met een ongekwalificeerd onderdeel *open*; CH11-stroom bij elk commando (TS-MCB-10) | `test_resistor_verdict_is_not_a_path_verdict`, `test_body_diode_energy_bound_is_charge_times_vf` | IMPLEMENTED (model, docs); kwalificatie OPEN (O-61) |
| CA-60 | derde review PR #4 O-33; bijgestuurd door Vincent 17-12 | O-33 werd een kwalificatievraag over de bestaande weerstanden | LC200 en weerstanden zijn een gegeven; HW-017 §7 is nu een detectie- en reactietabel van de MCB (R1…R5); toelating HiCap × 10P1S is een profielbesluit van Vincent | `test_o33_single_cell_hicap_profile`, `test_o33_ten_cells_do_not_lower_the_initial_power` | IMPLEMENTED (docs) |
| CA-61 | Vincent 17-12 | HW-017 §7 noemde alleen systeemfouten (software); de fysieke detectie van wat het zwaar heeft ontbrak | §7.1: verschilstroom met één LEM om beide busbars (D-05 besloten), spanningsval per pool over de scheider als profiel en trend, open weerstand uit R = U/I, weerstand naar behuizing via IMD + LEM; TS-MCB-16/17, TS-CH11-10, O-62 | `test_open_resistor_halves_the_module_current`, `test_contact_drop_profile_needs_load_current_not_the_3_a_test` | IMPLEMENTED (docs, model); hardware OPEN |
| CA-62 | vierde review PR #4 (ChatGPT) arm C | eisen telden twee armen en tien modules; een generieke all-on of R3 kon een CAP/IND-cel meenemen | HC-1, herstel en interlockcontrole op alle fysieke armen en iedere bereikbare module; maskers en R3 alleen RES | `test_heartbeat_restore_needs_every_reachable_module`, `test_masks_and_r3_never_switch_reactive_cells` | IMPLEMENTED (model, eisen) |
| CA-63 | vierde review CAP-cel | alleen de softwarevolgorde als bewijs van ontlading | sluiten na geldige meting V_DA − V_B met begrensd pad; passieve ontlaadweerstand | `test_cap_close_needs_a_valid_measured_step` | IMPLEMENTED (model); proto OPEN |
| CA-64 | vierde review scopemassa + arm C datalijnen | "IMD bewaakt de scopebarrière" klopte niet (IMD meet tegen CHASSIS, mantel ligt aan PE); een derde afsluiting gaf 161 mV < 200 mV | BNC's geïsoleerd in het paneel, massanetten apart, IMD-proef; RS-485-segmenten met twee afsluitingen (O-67) | `test_third_arm_breaks_the_failsafe_bias` | IMPLEMENTED (docs, model); proto OPEN |
| CA-65 | vierde review V2 en `contact_state` | V2 als unieke diagnose per contact; `contact_state(0, 14.4, 0)` gaf `closed` voor een open scheider met geladen bankzijde | V2 = trend pluspad; per contact twee Kelvin-punten; "dicht" vraagt een meetstroom | `test_contact_state_recognition` | IMPLEMENTED (model, docs) |
| CA-66 | vierde review fasekalibratie (eigen fout) | fase op nul zetten op de eigen bank kalibreert de zelfinductie weg die we willen zien | onafhankelijke bekende fase of gekarakteriseerde Z(f); relatieve fase van beide ketens | — (meetprocedure) | IMPLEMENTED (docs) |
| CA-67 | vierde review RLC-stroom | 41,8 A RMS als algemene bovengrens | geldt alleen ohms; profiel begrenst RMS/piek van S1 en elke RLC-tak | `test_review4_examples` | IMPLEMENTED (docs, eis) |
| CA-68 | vierde review TS-MCB-09 | `residual_path_verdict_full` gaf `permitted` bij lege of gedeeltelijke invoer | het profiel levert de vereiste elementen; ontbrekend of leeg → `open` | `test_resistor_verdict_is_not_a_path_verdict` | IMPLEMENTED (model) |

Volledige koppeling van CDR-001: `docs/reviews/CDR-001.md`.
