# Requirements — Thunderstruck V0.1

Status: **U** = gebruikersbesluit, **P** = voorstel/ontwerpdoel, **O** = open. Toets: de pytest-test of
de prototypeproef die de requirement aantoont. "Proto" betekent dat er alleen bewijs kan komen uit een meting
aan hardware.

> **Intended use:** zie `docs/scope.md`. Requirements worden aan die scope getoetst.

> **Stand 16-12-2026:** de ontwikkelfase LC200 RC2 is afgesloten. Per requirement staat het bewijs en het open
> kwalificatiepunt in de verificatiematrix `docs/verification/VM-001-lc200-rc2.md`. Requirements voor de hoofdcontroller:
> concept TS-MCB-*/TS-CH11-* onderaan (status P), achtergrond in `HANDOVER-MAIN-CONTROLLER.md` en HW-017.

## Systeem

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-SYS-01 | U | 10 identieke, galvanisch zwevende LC200-modules, elk met 2 × 1,2 Ω / 100 W geïntegreerd in de cartridge (0,6 Ω, ADR-0007). | `test_nominal_currents_match_requirements` |
| TS-SYS-02 | U | Handmatig 4 mm-patchpanel voor serie/parallel. Er is geen gemeenschappelijke referentie tussen cellen. | ADR-0002, proto |
| TS-SYS-03 | U | CH11: onafhankelijke referentiemeting van de totale DUT-stroom (doel ±400 A piek) en -spanning, met een eigen geïsoleerd meetdomein. | ADR-0006 (open) |
| TS-SYS-04 | U | Hardwarematig default-off: zonder voeding, heartbeat of firmware zijn beide FETs uit. | proto |
| TS-SYS-05 | U | Mains is uitgesloten in V0.1. Bereik: 0–16 V DC (beide polariteiten) en 0–16 V RMS AC. | — |
| TS-SYS-06 | U | Budget voor het complete Thunderstruck-instrument: **≤ €500**. Per LC200 is €8–12 aan elektronica het streven. Assemblagekosten bij 2/10/20 stuks nog bepalen. | O-07 |
| TS-SYS-07 | U | LC200 is publiceerbaar als open-source hardwaremodule, onafhankelijk van de GoodWe-behuizing. | O-14 |

## Vermogen

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PWR-01 | U | Nominaal 26,7 A DC en 37,7 A AC-piek per cel; **worstcase 28,0 A DC / 39,6 A piek** (−5 % weerstanden, koude switch; HW-004, CA-44). Stroommeetbereik minimaal ±50 A; de laagste trip-hoek (49,0 A) ligt daarboven. | `test_nominal_currents…`, `test_current_lsb_and_range`, `test_cell_bound_dc_and_ac_peak`, `test_lowest_trip_corner…` |
| TS-PWR-02 | U | Back-to-back N-MOSFETs met common source; blokkeren in beide richtingen als ze uit zijn. **RDS(on) ≤ 3,8 mΩ per MOSFET warm** (ontwerpdoel bij p_FET ≤ 3 W en 28 A pulsstroom; was ≤ 4 mΩ; REVIEW-002 M3). Geselecteerd part ≈ 2 mΩ. | `test_losses_at_4_mohm_per_mosfet` |
| TS-PWR-03 | P | Het continue vermogen wordt begrensd door het **laagste** van: de rating van de weerstanden (alleen met gekwalificeerde koeling) en het koelvermogen van het instrument (TS-THERM-05, OPEN). Geen claim van 2 kW continu (`docs/scope.md`). De test `test_resistor_bank_is_the_continuous_thermal_ceiling` is een formuleregressie, geen bewijs. | TS-THERM-05 |
| TS-PWR-04 | P | De weerstand van schakelaar en shunt (~1,4 % van de cel) wordt niet als fout behandeld: de cel meet haar eigen R. | `test_insertion_resistance…` |
| TS-PWR-05 | P | **Minimale V_DS-rating** volgt uit de TVS- en transiëntenanalyse (clamp bij werkelijke foutstroom + overshoot); die analyse staat OPEN. **Los daarvan** is de 80 V-klasse (IPT012N08N5) als component geselecteerd op prijs en marge; die keuze bewijst de minimumrating niet. | `test_clamp_energy…`, `test_drain_overshoot…`, TVS-pulsanalyse |

## Meten

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-MEAS-01 | U | Vierpolige Kelvin-shunt van 0,5 mΩ tussen S1 en S2, uitsluitend differentieel gemeten (INA181A2, gain 50). | ADR-0002 |
| TS-MEAS-02 | U | Gebufferde referentie op 1,65 V voor bidirectionele meting. | `test_ina181a2_transfer_table` |
| TS-MEAS-03 | P | Interne 12-bit ADC van een STM32: 32,2 mA/LSB, nominaal bereik ±62 A (uitgangsswing nog verifiëren). | `test_current_lsb_and_range` |
| TS-MEAS-04 | U | Lokale bipolaire spanningsmeting V_A–V_B, stroom, temperatuur en energie. Bij AC wordt P berekend uit gesynchroniseerde U/I-samples. | proto |
| TS-MEAS-05 | U | Alle 11 kanalen worden gesynchroniseerd gesampled. De plausibiliteitscontrole is **topologieafhankelijk**: KCL per serietak, KVL per parallelgroep, de netwerkklem tegenover CH11 na de kabelval, en Σ P_cel + kabelverlies = P_CH11. **Niet** Σ I_cel = I_CH11 (fout in serie, CDR F-01). | `test_balance.py` |
| TS-MEAS-06 | U | Een cel die 26 A schakelt, mag in een naburige cel geen meetfout van meer dan 1 LSB-klasse (~50 mA) veroorzaken. | proto (crosstalktest) |
| TS-MEAS-07 | V | Bipolaire U-meting geldig bij alle polariteiten en schakeltoestanden: common-mode- en differentieel bereik, open-switch-spanning (≤ V_bron), ADC-ingangsbeveiliging, geen back-powering of fout gedrag zonder AUX (CDR F-08). | schematic review, proto |
| TS-MEAS-08 | P | Onzekerheidsbudgetten voor I, U, R, P en E. Model voor I (na REVIEW-002 M5): ongekalibreerd ≈ 5 % bij 20 A; gekalibreerd **≈ 1,6 % worstcase / 0,7 % RSS** bij ΔT 40 K. De grootste termen zijn offsetdrift (REF + INA ≈ 160 mA). U/R/P/E nog op te stellen; Cu-/soldeer-TCR, ADC-offsetdrift en timing ontbreken nog. | `test_uncertainty.py` |
| TS-MEAS-09 | P | **Auto-zero** van de stroommeting zodra de FET's van een cel uit staan (geen BOM): verwijdert de dominante offsetdrift. In de topologieverificatie geeft het all-off-masker de nulpunten. | `test_offset_drift_dominates…`, `test_fixed_channel_offsets_need_auto_zero` |

## Diagnose

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-DIAG-01 | P | Detectie van een vastzittende FET, een open weerstand en een afwijkende contactweerstand (via de gemeten R). | proto |
| TS-DIAG-02 | U | Grof V_DS-pad (±30 V): alleen defectdetectie. Bij 20 A is de resolutie 0,73 mΩ/LSB. | `test_coarse_vds_path…` |
| TS-DIAG-03 | U | Fijn V_DS-pad (±200 mV, geclampt) is **optioneel**: footprint, DNP in V1.0. Resolutie 4,9 µΩ/LSB, maar resolutie is geen nauwkeurigheid (offset en drift domineren). | `test_fine_vds_path…` |
| TS-DIAG-TOPO-01 | U | Topologievalidatie met de RD6006, stroombegrensd (5 V / 3 A), vóór het armen. | ADR-0005 |
| TS-DIAG-TOPO-02 | P | Standaard met 22 maskers (alles uit, alles aan, 10 × één aan, 10 × alles-behalve-één). Alle 1024 maskers zijn beschikbaar als uitgebreide test. | `test_structured_mask_family_size`, `test_n10_single_patch_errors…` |
| TS-DIAG-TOPO-03 | P | Ononderscheidbare klassen zijn gedocumenteerd: serievolgorde (elektrisch irrelevant) en bypass-draad ≡ niet-aangesloten cel. | `test_series_order…`, `test_bypass_wire…` |
| TS-DIAG-TOPO-04 | P | Actieve topologietest (FEAT-001): afhankelijkheidsmatrix uit de n maskers "alles-behalve-één" → serietakken; de open cel in een serietak ziet ≈ V_bron. | `test_ten_in_series…`, `test_two_strings…`, `test_open_cell…` |
| TS-DIAG-TOPO-05 | U | Notatie nPmS (n parallelle strings van m in serie, ADR-0010). De oude notatie "5S2P" is dubbelzinnig en vervalt. | `test_same_resistance_different_nesting…` |
| TS-DIAG-TOPO-06 | P | Maskers met ≥ 2 open cellen in één tak alleen op stroom interpreteren (zwevende knoop, deler- en lekafhankelijk). | FEAT-001 |
| TS-DIAG-TOPO-07 | U | Vermogensbedrijf pas na een geslaagde topologieverificatie. | firmware |

## Beveiliging

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PROT-01 | U | Bidirectionele hardware-window-comparator met een vergrendelde shutdown, onafhankelijk van de firmware. Trip over alle tolerantiehoeken +49,0…+53,8 A; overleving gerekend vanaf de hoogste hoek (HDA2-05, CA-37). | `test_trip_window_tolerance_corners`, `test_survivability_uses…`, proto |
| TS-PROT-02 | U | De volledige uitschakelketen is doorgerekend (versterker, comparator, latch, driver, gate-ontlading). Het snelle pad zit vóór het anti-aliasfilter. | `test_latency_converts_into_peak_current` |
| TS-PROT-03 | U | Bidirectionele TVS over drain–drain, gedimensioneerd op pulsenergie. **De tests onderbouwen het gedrag bij foutstroom (93–290 A) niet: V_c geldt alleen bij 35,7 A (REVIEW-002 M1).** Een clampwaarde is een `ClampPoint` met geldigheidsstroom (HDA2-04, CA-36); strikte xfail tot de karakterisering (O-39). | `test_clamp_energy_formula_with_assumed_voltage_only`, `test_datasheet_clamp_point…`, xfail `test_selected_tvs_clamp…` |
| TS-PROT-04 | U | Drain-overshoot inclusief parasitaire L tussen TVS en FET. **Idem: overshoot gerekend met V_c = 42 V buiten het datasheetpunt (REVIEW-002 M1).** | `test_drain_overshoot…` |
| TS-PROT-05 | U | Kortsluitstroom berekenen met de **minimale koude** padweerstand, **per toegelaten bron** (worstcase accu 2,98 kA door de cel; HiCap 3,64 kA bij ESR 2 mΩ ASSUME, HDA-05). Zekering per module plus centrale bronbeveiliging; DC-afschakelvermogen ≥ 1,5 × de beschikbare stroom. | `test_worst_case_uses_cold…`, `test_fuse_breaking_capacity_check` |
| TS-PROT-06 | U | Aparte gateweerstanden: langzaam aan, snel uit. | `test_gate_turnoff_time` |
| TS-PROT-07 | U | Hardware-heartbeat: EN als pulstrein via de isolator; valt die weg, dan gaat de cel uit. | proto |
| TS-PROT-08 | U | Een externe bypass ligt buiten elke module. Alleen de centrale bronbeveiliging in het CH11-pad kan die onderbreken: DC-afschakelvermogen ≥ 1,5 × de bypassstroom van de **zwaarste toegelaten bron**. Accu: 4,87 kA → 7,3 kA. HiCap (16 V, ESR 2 mΩ ASSUME): 6,4 kA → **9,6 kA zolang de ESR niet gemeten is**; bij een gemeten ESR ≥ 2,8 mΩ blijft de accu dimensionerend (7,3 kA). De eindige energie van de HiCap geeft geen korting: op de tijdschaal van een zekering zakt de spanning < 2,5 % (HDA-05, O-32). Bewijs via fabrikantgegevens, geen kA-beproeving. | `test_external_bypass…`, `test_central_breaking_capacity_depends_on_hicap_esr`, `test_hicap_is_a_stiff_source…` |
| TS-PROT-09 | U | Brown-out en reset: tijdens een MCU-reset, brown-out, AUX-uitval of firmwarehang blijven de gates uit (pull-downs, BOR actief); een vergrendelde fout blijft zichtbaar (rode LED via de hardware) (CDR F-10). | schematic review, fault-injectie |
| TS-PROT-10 | P | Load steps worden deterministisch uitgevoerd op een SYNC-trigger (ADR-0003), niet op het moment dat het RS-485-bericht binnenkomt. Communicatieverlies → heartbeat-timeout → uit (CDR F-10). *(13-12: geen SYNC-ader; de trigger is een broadcastframe over RS-485, ADR-0003 A + C.)* | firmware, proto |
| TS-PROT-11 | U | De heartbeat wordt gegenereerd door de **controllersoftware** in zijn hoofdlus, niet door een vrijlopende hardwaretimer. Een vastgelopen controller stopt dan de heartbeat. Een vastgelopen MCU in de cel ziet de controller (geen antwoord) → heartbeat naar die cel stopt (REVIEW-002 M7). *(**Herzien 16-12, besluit Vincent (HC-1):** in RC2 is HEARTBEAT één gedeelde ader per kabelarm. Individuele modules worden via RS-485 bestuurd en uitgeschakeld. Bij verlies van communicatie met een module de actieve test afbreken en beide gedeelde heartbeatlijnen stoppen. Geen wijziging aan LC200 RC2.)* | firmware review, fault-injectie |
| TS-PROT-12 | U | UVLO van de gatevoeding ligt **boven** de spanning waarbij de FET volledig in geleiding is (V_GS waarbij de RDS(on)-specificatie geldt), zodat een wegzakkende rail de FET's niet lineair aanstuurt. Worstcase lineair: V²/4R ≈ 107 W per cel (REVIEW-002 M7). Rev. A: externe comparator-UVLO 7,9 V op / 7,6 V af, boven het 6 V-specificatiepunt (1,7 mΩ max) en onder de laagste 12 V-rail (10,1 V); de interne UVLO van de UCC27511 (max 4,65 V) is te laag (HW-002). | `test_uvlo_sits_between…`, schematic review |

## Isolatie en massa

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-ISO-01 | U | Eén geïsoleerde DC/DC per cel (**AUX 24 V** → 12 V, 1 W-klasse, B2412S; 12 V/B1212S als alternatieve BOM-configuratie, O-13), gefilterde secundaire rails. CH11 krijgt een eigen domein. | ADR-0002, proto |
| TS-ISO-02 | U | Expliciete massanetten. Geïsoleerde domeinen van verschillende cellen worden nooit verbonden. Het koellichaam is geen referentie. | KiCad ERC + review |
| TS-ISO-03 | U | Retourstroom van de gate driver loopt niet door het analoge retourpad. | layoutreview, proto |
| TS-ISO-04 | V | Integriteit van de AUX: minimale last van de DC/DC ≥ 9 mA (≈10 %; nullastspanning niet gespecificeerd, klonen ±15 %), overspanningsbegrenzing op de 12 V-rail onder V_GS max en de VDD max van de driver, UVLO op de gate-driver-voeding, isolator-failsafe (CDR F-06). Rev. A: 2 × 2,7 kΩ (8,9 mA bij 12 V), SMAJ15A, comparator-UVLO, **CA-IS3742LN (default low)** zodat DE laag blijft bij een dode ingangszijde (HW-002). | `test_minimum_load…`, proto |

## LC200-module (ADR-0007)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-LC-01 | U | Zelfstandige module: 2 × 1,2 Ω / 100 W, PCB, 3D-printbaar draagframe, 2 × 4 mm banaanbus bovenop. Zonder aanpassing van andere modules te vervangen. *(RC2: drie 4 mm-aansluitingen A/B/L op M6-torens, HW-013, ADR-0007 §2.)* | review, proto |
| TS-LC-02 | U | Weerstanden rechtstreeks op het aluminium. Het kunststof frame ligt nooit in het thermische pad. | thermische proto |
| TS-LC-03 | U | Banaanbussen mechanisch gedragen door het frame; geen insteekkrachten op soldeerverbindingen. *(RC2: gedragen door de messing torens op de vermogensprint en de beugel, ADR-0007 §2.)* | mechanische proto |
| TS-LC-04 | U | Banaanbus en patchkabel met een geverifieerde rating ≥ 30 A continu en geschikt voor pulsen. Een bus voert alleen de stroom van de eigen module. De gezamenlijke hoofdstroom gaat via busbars, nooit via doorgeluste 4 mm-verbindingen. | `test_per_module_current…`, datasheet |
| TS-LC-05 | U | PCB en frame samen parametrisch ontworpen; maten volgen na ontvangst van de weerstanden. | O-08 |
| TS-LC-06 | U | Dezelfde PCB voor een losse LC200 en voor grote banks (terminatie selecteerbaar). Losse werking met AUX-voeding + USB-RS485 + een heartbeatbron. | proto |
| TS-LC-07 | U | Unieke module-ID; kalibratiecoëfficiënten in het eigen flashgeheugen van de module. | firmware |
| TS-LC-08 | V | Vermogensverbindingen gekwalificeerd: banaanbus, stekker, patchkabel, PCB-contactvlak en busbar op contactweerstand, temperatuurstijging bij continue stroom en puls, en insteekcycli (CDR F-05). | meting |
| TS-LC-09 | U | Printverdeling (ADR-0015): de vermogensprint is autonoom veilig; de controller is afneembaar, zonder de vermogensprint te wijzigen. Board-to-board: CES-1xx-01-S-D onder de controller op TSW-1xx-07, insteek binnen het venster 2,62–4,06 mm over de tussenruimte 10 ± 0,5 mm (HW-016 F-1). | `test_low_profile_socket_under_the_controller`, `test_board_to_board_pinout`, `test_power_board_can_be_tested_alone_with_its_protection_active`, kwalificatie C-15 |

## Mechaniek en dock (HW-001)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-MECH-01 | U | Het koellichaam is leidend; de behuizing wordt aangepast (binnenframe uitzagen of uitslijpen nadat de layout vastligt). Geen extra heatspreader of thermische overgang zonder aangetoonde noodzaak. | review (besluit zonder rekenclaim) |
| TS-MECH-02 | U | Geen IP-classificatie: laboratoriuminstrument voor binnen. Rubberafdichting mag vervallen; de afdichtingsgroef dient als geometrische referentie; ventilatieopeningen zijn toegestaan. | — (besluit, geen toets nodig) |
| TS-MECH-03 | U | Mechanische stijfheid en aanraakveiligheid blijven eisen. Hete oppervlakken (weerstanden, koellichaam) afgeschermd door het LC200-frame of gemarkeerd. | review, thermische proto |
| TS-MECH-04 | U | De vermogensmodule (koellichaam + LC200's + busbars) is zelfstandig demontabel; originele bevestigingspunten blijven waar dat praktisch is. | review |
| TS-MECH-05 | U | Bouwvolgorde volgens HW-001 (reinigen → maten weerstanden → bezetting → gaten en bedrading → montage → uitsparing → behuizing → integratie → koeling). Niet zagen of boren voordat de bezetting met gemeten maten vastligt. | — (procesbesluit) |
| TS-MECH-06 | U | 10 LC200-cartridges (paar + PCB erboven) op het koellichaam. **Fysiek aangetoond** met een voorlopige indeling (12-12-2026): 3 paren dwars, 2 × 2 langs, 3 paren dwars (HW-002 §1). Het rechthoekmodel (lip-nesting) blijft alleen een rekenmodel. Definitieve posities na de 3D-scan. | foto's 12-12-2026, `test_layout.py`, CAD na 3D-scan |
| TS-MECH-07 | U | **Eén universele LC200-PCB** die zowel recht als 90° gedraaid op een weerstandspaar gemonteerd kan worden, omdat de indeling beide oriëntaties gebruikt. Geen oriëntatie-afhankelijke componenten of aansluitingen; bus, daisy en weerstandsaansluiting zo plaatsen dat beide oriëntaties bedraadbaar zijn. | layoutreview na 3D-scan; geen rekenclaim |

## Thermische bewaking

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-THERM-01 | U | 2 × NTC per module, één per weerstand, plus een optionele NTC bij de MOSFETs (footprint). | schematic |
| TS-THERM-02 | P | Asymmetriedetectie: een temperatuurverschil tussen beide weerstanden boven een drempel geeft een fout (slechte thermische montage, open weerstand, scheve stroomverdeling). Drempel bepalen bij thermische karakterisering. | proto |
| TS-THERM-03 | P | Plausibiliteit: gemeten opwarming tegenover het elektrische vermogen (RC-model, PL240/LVL-05). Een afwijking blokkeert het armen. | proto |
| TS-THERM-04 | P | Een NTC-fout (open of kortgesloten) geeft een fout en de module blijft uit. | firmware |
| TS-THERM-05 | V | Thermische karakterisering (koellichaam gewogen: 2,2 kg, C_th ≈ 1 980 J/K; een puls van 5,6 s dringt maar ~15–21 mm door, dus de basisplaat bepaalt de lokale ΔT; HW-001 §5), met vier grootheden apart: **thermische capaciteit** (pulsenergie, adiabatisch), **thermische weerstand** (wikkeling → behuizing → koellichaam), **transiënte thermische impedantie** Z_th(t) en **continu koelvermogen** (met en zonder fans). Zowel pulsenergie als continue dissipatie worden gemeten op het GoodWe-koellichaam; de massa wegen. Geen claim van 2 kW continu (CDR F-04, AUDIT-001 #1). | thermische meting, `test_thermal.py` (model) |
| TS-THERM-06 | U | **Thermisch management**: derating en testinhibit op basis van gemeten temperatuur én pulsenergie, met een model van de vertraging tussen wikkeling, behuizing en NTC (de wikkeling is warmer dan de NTC meet). Grenzen volgen uit TS-THERM-05. | firmware, proto |
| TS-THERM-07 | U | Melding bij thermische testinhibit, optioneel als gebruikerstekst: **"Toedeledoekie! Wacht maar lekker met je test."** Automatisch herstel na afkoeling. | UI |

## Hulpvoeding en adressering

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-AUX-01 | U | Twee identieke daisy-connectoren met AUX+, SYS_GND, RS-485, HEARTBEAT en eventueel SYNC, 1:1 doorgelust. *(RC2, besluit 13-12: één SATA-voedingsconnector per controller (J303) aan een splitterkabel met 5 aders, zonder SYNC; HW-010 §2a, HW-016 F-2.)* | schematic |
| TS-AUX-02 | U | **5 V vervalt**: met 1 pin per rail haalt hij 2 modules per voedingspunt (10 modules lukt niet). | `test_5v_single_pin_chain…` |
| TS-AUX-03 | U | AUX is een gestandaardiseerde LC200-interface van **24 V** (besluit O-13; 12 V als alternatieve BOM-configuratie) met 2 pinnen per rail, volledig onafhankelijk van de DUT. Railstroom ≤ pinrating × derating (0,8) / aandeel van de zwaarstbelaste pin (0,65); 2 × 3 A geeft ~3,7 A bruikbaar, niet 6 A (ASSUME, O-15). | `test_parallel_pins_are_not…`, `test_24v…`, `test_aux_24v_is_selected` |
| TS-AUX-04 | P | Wordt het maximum per voedingspunt overschreden, dan komt er een extra voedingspunt (bij 40 modules er minimaal twee). | `max_modules_per_feed` |
| TS-ADDR-01 | U | Adressering via STM32-UID + RS-485-discovery met afhandeling van botsingen (CRC-fout → zoekboom splitsen; na elk geldig antwoord dezelfde tak opnieuw doorzoeken vanwege driver-dominantie). Het RS-485-adres staat los van serienummer en positie. | `test_discovery…` |
| TS-ADDR-02 | U | Dubbele UID's: via de bus **niet gegarandeerd detecteerbaar** (bit-identieke frames). Random nonce + herhaalde PING (probabilistisch) plus deterministische vangrail: aantal en serienummers tegenover de configuratie, en de topologietest. | `test_identical_uids_…`, `test_duplicate_detection_with_capture…` |
| TS-ADDR-03 | U | Eén RGB-status-LED per LC200: uit / groen ready / blauw active / geel derating / rood fault latched (door hardware gestuurd) / knipperend blauw identify. | ADR-0008, schematic |

## Identificatie en manufacturing registry (ADR-0008)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-ID-01 | U | Permanent, oplopend serienummer `LC200-NNNNNN`, toegekend bij productieprogrammering. Wordt nooit hergebruikt; opnieuw programmeren van dezelfde UID geeft hetzelfde nummer. | `test_provisioning…`, `test_reprovisioning…`, `test_serials_are_never_reused` |
| TS-ID-02 | U | Centraal manufacturing-register. Detecteert een dubbel uitgegeven serienummer en een UID onder twee serienummers. | `test_register_with_…` |
| TS-ID-03 | U | Manufacturing record (write-once, CRC32) in een gereserveerde flashpagina, gebonden aan de UID van de chip. | `test_manufacturing_record_…`, `test_record_cannot_be_written…` |
| TS-ID-04 | U | Firmware-updates laten manufacturing- en kalibratierecords ongemoeid; een image dat in gereserveerde pagina's schrijft, wordt geweigerd. | `test_firmware_update_preserves…`, `test_firmware_image_touching…` |
| TS-ID-05 | U | Kalibratie is gekoppeld aan het serienummer, nooit aan de positie. De revisie loopt alleen op. | `test_calibration_is_bound…` |
| TS-ID-06 | U | Bootcontrole: niet geprovisioned, corrupt, gekopieerd (UID-mismatch) of niet gekalibreerd → module blijft uit. | `test_boot_check…` |
| TS-ID-07 | U | Logische positie te configureren in de controller. Vervanging en verplaatsing worden in de instrumenthistorie vastgelegd. | `test_module_replacement…`, `test_move_is_logged` |
| TS-ID-08 | U | Vóór het armen: dubbel serienummer, adresconflict, UID-mismatch, onbekende, ontbrekende of ongeplaatste module → armen geweigerd. | `test_bus_check…` |
| TS-ID-09 | U | Label met QR-code en leesbaar serienummer. Geen hardware voor fysieke positieherkenning. | review |
| TS-ID-10 | O | Levensloop per serienummer: bedrijfsuren, schakelcycli, max. temperatuur, cumulatieve energie. | later |

## Parasitaire eigenschappen van de vermogensweerstanden (TS-EMC)
Alle waarden zijn **VERIFY door meting**. De definitieve mechanische oriëntatie wordt pas na fysieke metingen vastgelegd.

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-EMC-01 | V | Zelfinductantie per draadgewikkelde weerstand meten (LCR-meter, meerdere frequenties, gemonteerd en los). | meting |
| TS-EMC-02 | V | Wederzijdse inductantie tussen beide weerstanden van een LC200 meten, in de beoogde montagepositie. | meting |
| TS-EMC-03 | V | Magnetische compensatie door omgekeerde elektrische aansluiting onderzoeken: L_eq = (L₁L₂−M²)/(L₁+L₂−2M); bij k = 0,5 levert omkeren 3× lagere L_eq op. | `test_reverse_connection…`, meting |
| TS-EMC-04 | V | Complexe impedantie Z(f) per LC200 van DC tot ≥ 100 kHz (relevant voor AC-bedrijf en voor de τ = L/R van het trippad). | `test_impedance…`, meting |
| TS-EMC-05 | V | Invloed van montage op het aluminium koellichaam (wervelstromen, verandering van L en R bij hoge f). | meting |
| TS-EMC-06 | V | Inductieve uitschakelenergie ½·L·I² per cel en voor de hele lus als invoer voor de TVS-dimensionering (ADR-0004). | `test_turnoff_energy…` |
| TS-EMC-07 | U | Minimaal lusoppervlak: heen- en retourgeleiders van het vermogenspad naast elkaar of gestapeld, TVS dicht bij de FET's, banaanbussen dicht bij elkaar. | layoutreview |

## Universele schakelaar (ADR-0009)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PLAT-01 | U | De switch-PCB bevat geen belastingswaarden. Het belastingsprofiel (R, P_cont, tolerantie) is configureerbaar en hoort bij het serienummer. | `test_limits_are_parameters…` |
| TS-PLAT-02 | U | Configuratie wordt geweigerd buiten de gekwalificeerde limieten (meetbereik, contactstroom, FET-dissipatie); duty- en pulslimieten worden gemeld. | `test_lc200_fits…`, `test_low_ohmic…` |
| TS-PLAT-03 | V | Banaanbussen op de PCB geschroefd met geleidende kraag, ≥ 32 A nominaal (datasheet), mechanisch gedragen door het frame. | datasheet, proto |
| TS-PLAT-04 | U | Kelvin-U-meting vanaf de vermogensaansluitvlakken. | layoutreview |
| TS-PLAT-05 | V | Vermogenspad gedimensioneerd op contactweerstand, koperverlies, stroomconcentratie en ΔT; geen onnodige interne bekabeling. | thermische simulatie, IR-meting |

## Actieve topologieverificatie (ADR-0010)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-VER-01 | U | Verificatie van de ingestelde configuratie (1P10S, 2P5S, 5P2S, 10P1S) met een stroombegrensde testbron en de maskers all-off, all-on, single-on en single-open. | `test_standard_masks_verify…` |
| TS-VER-02 | U | Single-open is verplicht: met all-on alleen zijn bruggen tussen strings en een verkeerde string in 10P1S onzichtbaar. | `test_all_on_alone_misses…` |
| TS-VER-03 | P | Het model omvat de ingangsimpedantie van de U-meting, MOSFET-lek, zwevende knooppunten (U van een open cel alleen bij single-open) en meetonzekerheid. Het tolerantievenster ≥ 5σ van de meetonzekerheid. | `test_mosfet_leakage…`, `test_tolerance_must_exceed…` |
| TS-VER-04 | U | Niet-onderscheidbare klassen zijn gedocumenteerd (bypass ≡ ontbrekend; volgorde binnen een string). Er wordt geen volledige discovery geclaimd. | `test_bypass_and_missing…` |
| TS-VER-05 | U | Vermogensbedrijf wordt pas vrijgegeven na een geslaagde verificatie. | firmware |
| TS-VER-06 | V | Hardwarebewijs: verificatie gemeten op 2 prototypes met echte patchkabels, inclusief bewust aangebrachte patchfouten. | proto |
| TS-VER-07 | U | De verificatie vereist dat CH11 de teststroom (≤ 3 A) oplost met σ ≈ 40 mA. Een CH11 voor ±400 A die dat niet haalt (bijv. een Hall-sensor van die klasse), vraagt een apart meetbereik of een aparte meting tijdens de test (REVIEW-002 M6). | CH11-keuze |

## Veiligheid (SFA-001, AUDIT-001 #2/#3; IEC 61010-1 als ontwerpreferentie, geen certificering)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-SAFE-01 | U | Weerstanden rechtstreeks op het gemeenschappelijke koellichaam. **CHASSIS is zwevend (niet aan PE) en bewaakt** (besluit O-24). | ADR-0002 |
| TS-SAFE-02 | U | Isolatiebewaking DUT+ en DUT− ↔ CHASSIS met een **schakelbare** hoogohmige meetbrug (afwisselend een bekende weerstand naar DUT+ en naar DUT−), zodat ook een symmetrische verslechtering wordt gezien. | schematic, proto |
| TS-SAFE-03 | U | Vóór het armen: isolatie van beide polen boven de drempel, anders inhibit. Een geaard CHASSIS samen met een geaarde DUT-pool wordt zo vooraf herkend. | `test_earthed_chassis_and_earthed_pole…`, proto |
| TS-SAFE-04 | U | Bij een isolatiefout: alle MOSFETs sperren via de gemeenschappelijke hardware-interlock, fault latch, zoemer, melding "ISOLATION FAULT – operate main disconnect switch", herstart geblokkeerd tot na een geslaagde isolatietest. | fault-injectie |
| TS-SAFE-05 | U | **De toestand moet vóór handmatige interventie al veilig zijn**; de lastscheider dient voor fysieke scheiding en herstel, niet als veiligheidsfunctie die op menselijke reactietijd leunt. Aangetoond via SFA-001 per topologie, aansluitconditie **en bron**. Waar dat niet aantoonbaar is, wordt de combinatie niet toegelaten (TS-SAFE-11, HDA-04); een risicoacceptatie vervangt deze eis niet. | `test_safety.py` (model), proto |
| TS-SAFE-06 | U | Hoofdzekering (afschakelvermogen volgens ADR-0004) en een handmatige, **voor DC gekwalificeerde** lastscheider in het DUT-pad. Een automatische contactor alleen als de SFA dat vereist. | datasheet, SFA |
| TS-SAFE-07 | P | *Tweede verdedigingslinie, voor als het chassis onverhoopt geaard raakt.* Strings van ≥ 2 cellen: oriëntatieregel "beide stringuiteinden aan de FET-zijde" (eerste cel omgekeerd). Dan is met een geaard CHASSIS en een geaarde DUT-pool geen enkele **wikkelfout** (knoop A) een kortsluiting. Gecontroleerd door de topologieverificatie (een omgedraaide cel is detecteerbaar). | `test_fet_ends_orientation…`, ADR-0010 | **Afgezwakt na REVIEW-002 C2a:** een fout van de thermal pad (knoop B) verslaat deze regel bij een geaard chassis; TS-SAFE-03 blijft de vangrail.
| TS-SAFE-08 | U | Strings van 1 cel (10P1S): oriëntatie helpt niet. Veilig door het zwevende CHASSIS (TS-SAFE-01); ontstaat er toch een aardverbinding van het chassis, dan TS-SAFE-03 (inhibit vóór het armen). | `test_single_cell_strings…` |
| TS-SAFE-09 | V | Zelftest van de isolatiebewaking (bekende testweerstand); bij een defecte bewaking geen armen. | proto |
| TS-SAFE-10 | U | Overspanning van de bron (HDA-06). CH11 meet vóór het armen en tijdens bedrijf drie grootheden apart: **DC-waarde** \|V_gem\| ≤ 16 V (beide polariteiten), **AC-RMS** ≤ 16 V en **piek** \|v\|max ≤ 22,6 V (= √2 × 16 V; een vervormde golfvorm met hogere crestfactor wordt op de piek geweigerd). Buiten een grens → geen armen + melding; tijdens bedrijf alarm. Voor de TVS telt alleen de momentane piek. TVS SMCJ26CA: **stand-off** V_RWM 26 V (lek gespecificeerd, marge 3,4 V boven 22,6 V; VERIFY), **breakdown** V_BR ≥ 28,9 V bij 1 mA (begin van geleiding; VERIFY), **clamp** V_C 42,1 V bij 35,7 A (datasheet, alleen bij een surge). Tussen V_RWM en V_BR is het lek niet gespecificeerd; boven V_BR stuurt een bron die stroom kan leveren de TVS van elke uitgeschakelde cel in geleiding (P ≈ V_BR × I_bron), ongeacht de FET-toestand: het instrument kan dan alleen melden. **De 24 V-acculader is geen DUT in rev. A.** | `test_arm_check_separates_dc_rms_and_peak`, `test_tvs_regions_standoff_breakdown`, proto |
| TS-SAFE-11 | U | Kortgesloten FET (HDA-04). Configuraties met ≥ 2 cellen per string zijn enkelfoutveilig (seriepartner), voor elke bron. Strings van 1 cel (10P1S) alleen met een bron waarvoor de vastgelopen cel zonder menselijke interventie veilig blijft (**bronafhankelijke bedrijfsbeperking**, geen extra hardware): **stroombegrensde labvoeding** (≤ 10 A, 60 W) toegelaten; **auto-accu** (265 W, geen energiegrens) **niet toegelaten** in 10P1S; **HiCap** (427 W begin, 25,6 kJ ≈ 15 × de energie per cel van een normale test) **OPEN** tot de pulsenergie van één cel gekwalificeerd is (O-26, TS-THERM-05) of de gebruiker de softwarereactie "alle gezonde cellen aan" kiest (2,56 kJ per cel). De bronklasse staat in het testprofiel; armen wordt geweigerd bij een niet-toegelaten combinatie bron × topologie. Hardwaredetectie van "stroom terwijl uit gecommandeerd" → zoemer + melding blijft als tweede laag (verkeerd opgegeven bron). Vervangt de eerdere RISK ACCEPTED. | `test_shorted_fet…`, `test_shorted_cell_stress…`, `test_single_cell_strings_are_source_dependent`, `test_hicap_into_one_stuck_cell…`, SFA-001 |
| TS-SAFE-12 | U | Elk metalen deel dat met een weerstand of FET in thermisch contact staat (koellichaam, apart FET-profiel of beugel, behuizing) is galvanisch verbonden met CHASSIS en valt onder de isolatiebewaking. Niets verbindt CHASSIS met PE: AUX-voeding klasse II of extern (HW-001 §8, O-24). Een NTC op een weerstand ligt op CHASSIS: alleen geïsoleerde uitvoeringen, en die isolatie hoort bij de barrière cel ↔ CHASSIS (HW-002 §4.2). | review, isolatiemeting proto |

## Hardware-capability (CDR F-14)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-CAP-01 | U | De eerste PCB-revisie sluit secundaire functies niet onbedoeld uit: vrije hardwaretimer(s) voor laagfrequente PDM, ADC-sampling getriggerd door SYNC, gate-driver-pad dat herhaald schakelen thermisch aankan, voldoende RS-485-bandbreedte, reserve-ADC/GPIO, testpunten voor kalibratie en diagnose, flashruimte (applicatie + gereserveerde pagina's). | capability review (`docs/design-freeze-criteria.md`) |

## Centrale vermogensketen — **voorstel** architectuursynchronisatie 13-12-2026 (ADR-0011…0014, SYNC-001)
Status **P** tot de gebruiker de conflicten C-01…C-17 heeft afgehandeld. Modelbewijs is geen hardwarebewijs.

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-MSP-01 | P | Tweepolige elektronische hoofdschakelaar: in aanvoer én retour een bidirectionele back-to-back-trap. Elke enkelfout (één FET kort of open) laat het systeem in beide richtingen blokkeren. | `test_every_single_fet_fault_still_blocks_both_directions`, `test_one_stage_alone_is_not_single_fault_safe` |
| TS-MSP-02 | P | Dimensionering op 278 A DC / 393 A piek (16 V RMS), niet op de nominale 263 A. | `test_263_a_is_the_nominal_value_not_the_design_maximum` |
| TS-MSP-03 | P | In normaal bedrijf schakelt de MSP stroomloos; laststappen en pulsvorm komen alleen van de cellen. | firmware, proto |
| TS-MSP-04 | P | Hardware-interlock: AND van actief-hoge ok-signalen, default uit, onafhankelijk van de applicatiesoftware; gate ook de HEARTBEAT naar de cellen (invulling TS-SAFE-04). | `test_interlock_default_is_off_and_every_input_is_necessary`, fault-injectie |
| TS-MSP-05 | P | Pre-arm diagnose van alle 16 gatepatronen met de cellen uit en een gedefinieerde last, bij elk armen, met de actuele polariteit (AC: beide halve perioden). | `test_dc_diagnosis…`, `test_ac_diagnosis…` |
| TS-MSP-06 | P | V_DS per trap bewaakt: body-diodegeleiding (≥ 0,5 V [A]) is onderscheidbaar van de aan-toestand (≤ 0,20 V bij 393 A) en geeft een trip. | `test_body_diode_conduction_is_distinguishable_from_on_state`, proto |
| TS-MSP-07 | P | Snelle overstroomtrip uit een shunt (niet uit de fluxgate); drempel ≥ 1,1 × de normale piek. Onderbreekt een bypass stroomafwaarts. | `test_example_trip_threshold…`, `test_msp_interrupts…`, SOA VERIFY |
| TS-MSP-08 | P | Eigen koellichaam voor de MSP-FET's, galvanisch CHASSIS; de isolerende pads horen bij de barrière die de IMD bewaakt (TS-SAFE-12). | review |
| TS-MSP-09 | P | Functioneel uitschakelen (MSP) is geen galvanische scheiding; patchen alleen met de isolatieschakelaar open. | — (bedieningsvoorschrift) |
| TS-ISW-01 | P | Isolatieschakelaar tweepolig, stroomloos bediend, I_th ≥ 278 A, I_cw gecoördineerd met de zekering, bij voorkeur een vooreilend hulpcontact (D-06). | datasheet |
| TS-ISW-02 | P | Kelvin-meting per pool met een mV- en een HV-bereik; overgangsweerstand dynamisch (ΔV/ΔI), synchroon met de MSP-stroom. | `test_resistance_resolution_and_why_dynamic_resistance`, `test_contact_state_recognition` |
| TS-ISW-03 | P | De meetbrug over de open contacten heeft ≥ 2 weerstanden in serie per been; lek- en downstreamgrenzen bij één fout volgens D-08. | `test_bridge_leakage_with_one_shorted_resistor` |
| TS-ISW-04 | P | Vastgelaste contacten worden alleen met een hulpcontact gedetecteerd; zonder hulpcontact wordt dat expliciet vermeld. | `test_welded_contact_needs_an_auxiliary_contact` |
| TS-ISW-05 | P | Contacttemperatuur met een geïsoleerde NTC per aansluiting, plausibiliteit tegenover I²R. Intermitterende contacten als R-pieken. | `test_intermittency_detector`, proto |
| TS-PRE-01 | P | Precharge-/diagnosepad stroomafwaarts van de isolatieschakelaar, parallel aan alleen de aanvoertrap; het overbrugt de isolatieschakelaar nooit. | review |
| TS-PRE-02 | P | Het pad overleeft een permanente kortsluiting stroomafwaarts (P ≥ V²/R). 230 V wordt apart gedimensioneerd. | `test_47_ohm_example_at_16_v_dc`, `test_47_ohm_example_is_unusable_at_230_v` |
| TS-PRE-03 | P | Bij een gesloten MSP draagt het pad < 5 mA: de startmotorpuls wordt niet afgevlakt. | `test_precharge_does_not_shape_the_load_pulse_once_msp_is_closed` |
| TS-PRE-04 | P | Het pad vervangt de topologieverificatie (ADR-0010) niet. | `test_precharge_cannot_resolve_one_missing_cell_in_10p1s` |
| TS-RCM-01 | P | De IMD blijft de veiligheidsfunctie van het zwevende systeem; de RCM is optioneel en ondersteunend; geen claim van aardlekbeveiliging (RCD). | `test_floating_system_first_fault_gives_no_residual_current`, ADR-0012 |
| TS-RCM-02 | P | Als er een RCM komt: één sommatiekern om beide geleiders, nooit het verschil van twee absolute sensoren. | `test_mA_residual_at_full_current_needs_single_core_summation` |
| TS-RLC-01 | P | RAW is de referentiemodus; elke andere modus wordt expliciet bijgeschakeld en in het testprofiel vastgelegd. | `test_only_raw_is_the_starter_reference` |
| TS-RLC-02 | P | In CAPACITIVE/FILTER kent de balanscontrole (TS-MEAS-05) de term C·dV/dt. | `test_capacitive_mode_breaks_the_plain_kcl_balance`, firmware |
| TS-RLC-03 | P | INDUCTIVE heeft een eigen bidirectionele clamp over de spoel; de energie gaat niet naar de cel- of MSP-TVS. | `test_inductive_mode_turnoff_energy` |
| TS-RLC-04 | P | Donorcomponenten alleen met gemeten waarden (geen aangenomen L, C, I_sat). | `test_donor_parts_refuse_unmeasured_values` |

## Hoofdcontroller (MCB) en CH11-print — **concept** (HW-017, SFMEA-001; 17-12-2026)
Status **P**: voorstel, niets aanvaard. Gebaseerd op HW-017 §4–§8 en de drie reviews op PR #4. Waar een eis van een
open besluit afhangt, staat dat erbij; die besluiten (D-01/05/06/09/10, N-1…N-4) blijven bij Vincent. LC200 RC2 wordt
niet gewijzigd: de controller past zich aan de bevroren interface aan. Elke BOM-regel die hieruit volgt, moet zijn nut
voor de werkelijke toepassing aantonen (D-14, HW-017 §1); bestaande hardware gaat voor.

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-MCB-01 | P | Eén heartbeatuitgang per fysieke SATA-arm (**A, B en C**, HW-019 §5), elk met een eigen buffer en serieweerstand. R_out met toleranties onder het nominale budget (1,1 kΩ bij V_IH 2,0 V van de CA-IS3742); ≤ 1 kHz, periode korter dan de kortste timeout. Een kortsluiting op één arm laat de andere werken. | `test_heartbeat_series_resistor_budget`, `test_heartbeat_load_per_arm_and_total`, proto HW-010 §7 op **alle drie** de armen met verkeer (O-58) |
| TS-MCB-02 | P | Hardware-interlock met **stopgeheugen** (AUDIT-002 A2-01, HW-020 §5.9): AND van IMD_OK, LEK_OK, MSP_OK (reserve) en LOOP_OK (draadlus door STOP, hulpcontact scheider en een normaal geplaatste testjumper, Schmitt-ingang) wist asynchroon een flipflop; alleen een bewuste ARM-flank na TS-MCB-04 zet hem weer. Elke onderbreking, ook korter dan een firmwareronde, blijft onthouden. Default laag, onafhankelijk van de applicatiesoftware. Elektronische ingangen worden vóór elk armen apart geforceerd (IMD/LEK via de meetmodule, MSP via de jumper); de mechanische contacten (STOP, hulpcontact) worden per sessie fysiek bediend, met teruglezing per knooppunt van de lus (**voorstel P, wijzigt de forceerregel van S-4**). Effect op **alle fysieke heartbeatuitgangen** controleren. | fault-injectie, proto; `test_heartbeat_output_has_datasheet_margin_with_150_ohm` |
| TS-MCB-03 | P | De heartbeat togglet alleen als elke bewakingstaak deze ronde een vers, geldig resultaat binnen haar deadline leverde (sequentienummer + node-ID); de toestemming wordt per ronde verbruikt; plus de window-watchdog van de MCU (S-1, CA-55, aanvulling op TS-PROT-11). | firmwaretest: één taak bevriezen terwijl bus en UI doorlopen → heartbeat stopt |
| TS-MCB-04 | P | Herstel na een stop pas na een verse bevestiging "uit" (met nonce) van **iedere module die heartbeat kan krijgen**, op elke arm, ook RLC-cellen buiten het profiel; de verwachte armen komen uit de MCB-configuratie: een arm die ontbreekt of onbekend is blijft uit, alleen een aantoonbaar lege arm telt als leeg; bevestigingen per (arm, adres), geen dubbel adres op een arm (`heartbeat_restore_allowed`, CA-62, CA-69, A2-04); anders blijft de heartbeat uit tot een power cycle van de 24 V. Geen automatische hervatting (S-26, CA-54). | herstelproef proto (O-58) |
| TS-MCB-05 | P | HC-1: bij communicatieverlies op welke arm ook de actieve test afbreken en **alle** heartbeats stoppen (S-7). Proef met 0, 1 en 2 extra nodes, uitval per arm, wegvallen van de meetmodule, IMD_OK, LEK_OK en STOP. | firmware, proto |
| TS-MCB-06 | P | RS-485-topologie **hangt af van de O-67-variant** (CA-72). Voorlopige variant (segment per arm): de MCB is een **uiteinde** van elk segment, met een afsluiting op de MCB en een op het verre einde, en **één biasnetwerk per segment**; JP302/JP303 alleen op de laatste LC200 van het segment (N-4). De systeembus is een eigen segment met eigen afsluiting en bias (HW-019 §3). De oude variant (MCB in het midden, geen afsluiting op de MCB) geldt alleen bij één doorgelust segment. | `test_third_arm_breaks_the_failsafe_bias`, review, discovery/CRC-proef (L-13) |
| TS-MCB-07 | P | 24 V-verdeling: omkeerbeveiliging (P-FET), TVS ≥ 26,4 V, een **schakelbare zekering met stroomterugmelding** per SATA-arm en voor de meet-piggyback (HW-020 §5.3), een zekering voor de ventilator; een armfout (IMON op foutniveau) wordt door de MCB **vastgehouden** met EN laag tot een bewuste herstart, de automatische herstart van de TPS27S100 geldt niet als vrijgave; de selectiviteit tussen armschakelaars, ingangszekering en de 5 A-bron is open (A2-02); AUX-meting, armen geweigerd buiten 21,6–26,4 V (S-8, S-10). Overspanningsbeveiliging per arm alleen als de componentfase het nut aantoont. | `test_aux_feed_stays_inside_the_ps401_input_range`, `test_arm_switch_current_limit_stays_above_the_worst_arm`, `test_imon_divider_reads_the_arm_and_survives_the_fault_level`, proto |
| TS-MCB-08 | P | Vermogensvrijgave alleen na `verify_for_release`: all-off eerst, alle 22 gestructureerde maskers precies één keer, elk meetrecord met het **actuele** sessiekenmerk van de controller. Ontbrekend, leeg, gemengd of verouderd blokkeert (invulling TS-VER-05; CA-57, CA-58). Precies de **tien RES-posities** in een toegestaan standaardnet, een geldig sessiekenmerk (niet-lege tekst of positief getal), per record het door de modules **bevestigde** masker gelijk aan het gevraagde, en één **onafhankelijk schaalpunt** CH11 tegen V1 van de meet-piggyback (A2-04/05). De maskers gelden voor de **tien RES-posities**; een generieke all-on, een topologiemasker of R3 schakelt nooit een CAP/IND-cel (`command_mask`, CA-62). | `test_release_requires_the_full_mask_plan`, `test_release_requires_the_current_session`, `test_release_needs_exactly_ten_res_positions`, `test_release_binds_each_record_to_the_acknowledged_mask`, `test_release_needs_an_independent_scale_point` |
| TS-MCB-09 | P | Toelating bron × topologie uit het testprofiel (N-1, nog open): per resterend pad eerst de weerstand (`residual_path_verdict`), dan het hele pad (`residual_path_verdict_full`); *open* telt als geweigerd. Accu × 10P1S geweigerd; HiCap × 10P1S geweigerd zolang O-33 open is. Een profielnaam bewijst niet dat er geen accu of lader aan hangt (S-20). | `test_single_bypass_resistor_across_the_source`, `test_resistor_verdict_is_not_a_path_verdict`, `test_single_cell_strings_are_source_dependent` |
| TS-MCB-10 | P | De MCB vergelijkt de CH11-stroom bij **elk** commando met de verwachting, ook bij alles uit; een afwijking → stop, zoemer, melding. Dit is de enige detectie van een korte D101 (S-28) en van een vastgeleidende LOAD achter een BYPASS (S-16). | nog geen test: drempel hangt af van het lage meetbereik (TS-CH11-02, O-56); firmware, fault-injectie proto |
| TS-MCB-11 | P | Reactie op een cel die geleidt terwijl hij uit is: test afbreken en melden. Bij een energiebegrensde bron (HiCap) de gezonde cellen aan zodat stroom en energie verdeeld worden; bij een bron zonder energiegrens (accu) of een onbekende bron niet, maar heartbeat stoppen en "open de scheider" melden. Deze reactie heft een stop door een isolatie- of communicatiefout nooit op (HW-017 §7). | `test_o33_ten_cells_do_not_lower_the_initial_power` (energie per cel /10), firmware |
| TS-MCB-12 | P | UI via USB-serieel naar een PC; testprofielen draaien op de MCB. Hostverlies = verlopen sessie: afbreken, geen automatische hervatting, een nieuwe sessie begint bij de precheck (hangt af van N-3; S-21). | firmware |
| TS-MCB-13 | P | Service: een communicatietest met alleen 24 V en een USB-RS485-adapter, apart van de functietest met bekende last en bekende isolatieweerstand. | proto |
| TS-MCB-14 | P | MSP als uitbreiding open houden: een interlockingang, een connector op de MCB en ruimte in de kast; geen MSP-elektronica in deze bestelling (hangt af van D-01). | review |
| TS-MCB-15 | P | MCB alleen op `SYS_GND` (USB inbegrepen); geen galvanische verbinding met `ISO_GND_11` behalve via de isolator. MCB en CH11-print zijn los te testen en los te vervangen; gecodeerde, vergrendelde connectoren (S-25). | review, ERC |
| TS-CH11-01 | P | Stroom, hoog bereik: ±400 A piek, gesynchroniseerd met de cellen (TS-SYS-03). Shunt in de DUT−-busbar aan de DUT-zijde van de scheider; dimensionering op 279,8 A DC / 395,7 A piek zonder MSP. | `test_bank_current_without_msp`, `test_ch11_single_shunt_needs_microvolt_resolution` |
| TS-CH11-02 | P | Stroom, topologietest: ≤ 3 A met σ ≈ 40 mA (TS-VER-07); het dynamisch bereik met één shunt is 80 dB. Keuze volgens N-2 (open): eerst de RD6006-uitlezing meten (O-56), terugval een aparte shunt als DNP. | `test_ch11_dynamic_range_is_80_db`, meting O-56 |
| TS-CH11-03 | P | DUT-spanning: DC, RMS en piek apart beoordeeld (TS-SAFE-10), meetbereik met marge boven 22,6 V. | `test_arm_check_separates_dc_rms_and_peak` |
| TS-CH11-04 | P | Geldigheid vóór elk oordeel: ruwe nulpuntcontrole vóór de auto-zero, eindige waarden, volledige set; U én I per masker tegen de voorspelling (CA-51). | `test_verification_rejects_a_dead_or_offset_ch11` |
| TS-CH11-05 | P | Na een bronwissel opnieuw nulpunt, bronspanning (T-11) en isolatie (T-13); na een patchwijziging vervalt de verificatie. | firmware |
| TS-CH11-06 | P | IMD: schakelbare brug DUT+/DUT− ↔ CHASSIS met zelftest op een bekende weerstand bij elk armen (TS-SAFE-02/09). Drempel en dekking van zwevende segmenten nog open (O-57). | proto |
| TS-CH11-07 | P | CH11 en IMD op `ISO_GND_11` (hangt af van D-10), met een geïsoleerde voeding en datalink naar de MCB; IMD_OK actief hoog via de isolator naar de interlock. | review, ERC |
| TS-CH11-08 | P | Het gedeelde domein apart beproeven: referentieverschuiving terwijl de link geldige frames levert, stilstaande data, open Kelvin-draad (S-13). | NEEDS-MEASUREMENT (O-59) |
| TS-CH11-09 | P | Geen galvanisch pad van `ISO_GND_11` naar USB of `SYS_GND`; de aansluiting van de RD6006 en zijn retour via USB of netaarde worden in het schema gecontroleerd (O-60). | review |
| TS-MCB-16 | U | Verschilstroom DC + AC met één LEM om beide busbars (Vincent 17-12). **Plaats (P, HW-019 §2):** comparator en ADC op de meet-piggyback; LEK_OK als eigen actief-hoge draad naar de interlock-AND op de MCB, onafhankelijk van busverkeer. Twee grenzen; waarden na de keuze van de LEM en een meting (O-62). Aanvulling op de IMD, die de eerste fout in het zwevende systeem ziet. | `test_floating_system_first_fault_gives_no_residual_current`, `test_mA_residual…` (ADR-0012), proto |
| TS-MCB-17 | P | Open weerstand: per module R = U/I uit de eigen LC200-meting; 0,6 Ω gezond, 1,2 Ω één weerstand open, oneindig beide open; daartussen drift (trend). Bevestiging via NTC-asymmetrie (TS-THERM-02). Reactie: module uit, melden, module aanwijzen. | `test_open_resistor_halves_the_module_current` |
| TS-CH11-10 | U | Spanningsval over de scheider per pool (Kelvin-taps aan beide zijden; Vincent 17-12; per contact alleen met twee Kelvin-punten op dat contact, anders heet het de trend van het pluspad, CA-65): mV-bereik als hij dicht is, V-bereik als hij open is. Contactweerstand ΔV/ΔI per test als profiel en over de tests heen als trend; stand open/dicht/twijfel; "dicht" alleen met een gedefinieerde meetstroom plus het hulpcontact; twijfel → niet armen. Geldt ook als de scheider later een relais wordt. | `test_contact_drop_profile_needs_load_current_not_the_3_a_test`, `test_contact_state_recognition`, proto |
| TS-MCB-18 | P | Vergrendelende STOP in de hardware-interlock van alle armen, met voorrang boven R3; ontgrendelen start niets (HW-019 §7). | fault-injectie, proto |
| TS-MCB-19 | P | CAP-cel: sluiten alleen na een geldige meting van de stap over het te sluiten pad (V_DA − V_B van die LC200) vlak ervoor, met een begrensd pad dat het profiel per patch aantoont; geen geldige meting, of een minimale padweerstand of stroomgrens die niet eindig en positief is → geblokkeerd (CA-70). Passieve ontlaadweerstand over elke C (CA-63). | `test_cap_close_needs_a_valid_measured_step`, proto |
| TS-MCB-20 | P | Het profiel begrenst de werkelijke RMS- en piekstroom van S1 én van elke betrokken RLC-tak; de koelgrens (41,8 A RMS) geldt alleen voor de ohmse last (CA-67). | `test_review4_examples`, firmware |
| TS-MCB-21 | P | Synchronisatie over de LC200-bus en de systeembus: gedeeld gebeurtenisnummer per trigger en gemeten tijdverschil (ADR-0003 A+C); de meetmodule bewaart golfvormen lokaal en levert resultaten (HW-019 §2). | firmware, proto |
| TS-MCB-22 | P | RS-485 met arm C: elke segment met precies twee afsluitingen en een rustspanning boven de ontvangerdrempel (O-67). | `test_third_arm_breaks_the_failsafe_bias`, proto met verkeer op de echte kabel |
| TS-CH11-11 | P | Alle BNC's (scope en trigger) geïsoleerd in het paneel; mantel, USB, `SYS_GND`, PE en CHASSIS apart in het schema; IMD-proef met en zonder scope en USB, met een bekende lekweerstand naar de mantel (CA-64, O-66). | review, proto |
| TS-CH11-12 | P | Fasekalibratie tegen een onafhankelijke bekende fase of de apart gekarakteriseerde Z(f) van de patch, nooit door de bank op Q = 0 te zetten; relatieve fase van beide volledige ketens (CA-66). Meetband: 10 kHz gekalibreerd, 100 kHz ontwerpdoel snelle paden (O-65). | meting |
