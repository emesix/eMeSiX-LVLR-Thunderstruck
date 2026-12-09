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
| TS-SYS-06 | U | Budget voor het complete Thunderstruck-instrument: **≤ €500**. Per LC200 is €8–12 aan elektronica het streven. Assemblagekosten bij 2/10/20 stuks nog bepalen. | O-07 |
| TS-SYS-07 | U | LC200 is publiceerbaar als open-source hardwaremodule, onafhankelijk van de GoodWe-behuizing. | O-14 |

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
| TS-DIAG-03 | U | Fijn V_DS-pad (±200 mV, geclampt) is **optioneel**: footprint, DNP in V1.0. Resolutie 4,9 µΩ/LSB, maar resolutie is geen nauwkeurigheid (offset en drift domineren). | `test_fine_vds_path…` |
| TS-DIAG-TOPO-01 | U | Topologievalidatie met de RD6006, stroombegrensd (5 V / 3 A), vóór het armen. | ADR-0005 |
| TS-DIAG-TOPO-02 | P | Standaard met 22 maskers (alles uit, alles aan, 10 × één aan, 10 × alles-behalve-één). Alle 1024 maskers zijn beschikbaar als uitgebreide test. | `test_structured_mask_family_size`, `test_n10_single_patch_errors…` |
| TS-DIAG-TOPO-03 | P | Ononderscheidbare klassen zijn gedocumenteerd: serievolgorde (elektrisch irrelevant) en bypass-draad ≡ niet-aangesloten cel. | `test_series_order…`, `test_bypass_wire…` |
| TS-DIAG-TOPO-04 | P | Actieve topologietest (FEAT-001): afhankelijkheidsmatrix uit de n maskers "alles-behalve-één" → serietakken; de open cel in een serietak ziet ≈ V_bron. | `test_ten_in_series…`, `test_two_strings…`, `test_open_cell…` |
| TS-DIAG-TOPO-05 | U | De configuratienotatie maakt de nesting expliciet; "5S2P" alleen is dubbelzinnig (twee varianten met 1,5 Ω). | `test_same_resistance_different_nesting…` |
| TS-DIAG-TOPO-06 | P | Maskers met ≥ 2 open cellen in één tak alleen op stroom interpreteren (zwevende knoop, deler- en lekafhankelijk). | FEAT-001 |
| TS-DIAG-TOPO-07 | U | Vermogensbedrijf pas na een geslaagde topologieverificatie. | firmware |

## Beveiliging

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-PROT-01 | U | Bidirectionele hardware-window-comparator met een vergrendelde shutdown, onafhankelijk van de firmware. | proto |
| TS-PROT-02 | U | De volledige uitschakelketen is doorgerekend (versterker, comparator, latch, driver, gate-ontlading). Het snelle pad zit vóór het anti-aliasfilter. | `test_latency_converts_into_peak_current` |
| TS-PROT-03 | U | Bidirectionele TVS over drain–drain, gedimensioneerd op pulsenergie. | `test_clamp_energy_and_time` |
| TS-PROT-04 | U | Drain-overshoot inclusief parasitaire L tussen TVS en FET. | `test_drain_overshoot…` |
| TS-PROT-05 | U | Kortsluitstroom berekenen met de **minimale koude** padweerstand (worstcase 2,98 kA door de cel). Zekering per module plus centrale bronbeveiliging; DC-afschakelvermogen ≥ 1,5 × de beschikbare stroom. | `test_worst_case_uses_cold…`, `test_fuse_breaking_capacity_check` |
| TS-PROT-06 | U | Aparte gateweerstanden: langzaam aan, snel uit. | `test_gate_turnoff_time` |
| TS-PROT-07 | U | Hardware-heartbeat: EN als pulstrein via de isolator; valt die weg, dan gaat de cel uit. | proto |
| TS-PROT-08 | U | Een externe bypass ligt buiten elke module (worstcase 4,87 kA). Alleen de centrale bronbeveiliging in het CH11-pad kan die onderbreken: DC-afschakelvermogen ≥ 7,3 kA (VERIFY). | `test_external_bypass…` |

## Isolatie en massa

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-ISO-01 | U | Eén geïsoleerde DC/DC per cel (AUX 12 of 24 V → 12 V, 1 W-klasse; B1212S/B2412S, O-13), gefilterde secundaire rails. CH11 krijgt een eigen domein. | ADR-0002, proto |
| TS-ISO-02 | U | Expliciete massanetten. Geïsoleerde domeinen van verschillende cellen worden nooit verbonden. Het koellichaam is geen referentie. | KiCad ERC + review |
| TS-ISO-03 | U | Retourstroom van de gate driver loopt niet door het analoge retourpad. | layoutreview, proto |

## LC200-module (ADR-0007)

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-LC-01 | U | Zelfstandige module: 2 × 1,2 Ω / 100 W, PCB, 3D-printbaar draagframe, 2 × 4 mm banaanbus bovenop. Zonder aanpassing van andere modules te vervangen. | review, proto |
| TS-LC-02 | U | Weerstanden rechtstreeks op het aluminium. Het kunststof frame ligt nooit in het thermische pad. | thermische proto |
| TS-LC-03 | U | Banaanbussen mechanisch gedragen door het frame; geen insteekkrachten op soldeerverbindingen. | mechanische proto |
| TS-LC-04 | U | Banaanbus en patchkabel met een geverifieerde rating ≥ 30 A continu en geschikt voor pulsen. Een bus voert alleen de stroom van de eigen module. De gezamenlijke hoofdstroom gaat via busbars, nooit via doorgeluste 4 mm-verbindingen. | `test_per_module_current…`, datasheet |
| TS-LC-05 | U | PCB en frame samen parametrisch ontworpen; maten volgen na ontvangst van de weerstanden. | O-08 |
| TS-LC-06 | U | Dezelfde PCB voor een losse LC200 en voor grote banks (terminatie selecteerbaar). Losse werking met AUX-voeding + USB-RS485 + een heartbeatbron. | proto |
| TS-LC-07 | U | Unieke module-ID; kalibratiecoëfficiënten in het eigen flashgeheugen van de module. | firmware |

## Thermische bewaking

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-THERM-01 | U | 2 × NTC per module, één per weerstand, plus een optionele NTC bij de MOSFETs (footprint). | schematic |
| TS-THERM-02 | P | Asymmetriedetectie: een temperatuurverschil tussen beide weerstanden boven een drempel geeft een fout (slechte thermische montage, open weerstand, scheve stroomverdeling). Drempel bepalen bij thermische karakterisering. | proto |
| TS-THERM-03 | P | Plausibiliteit: gemeten opwarming tegenover het elektrische vermogen (RC-model, PL240/LVL-05). Een afwijking blokkeert het armen. | proto |
| TS-THERM-04 | P | Een NTC-fout (open of kortgesloten) geeft een fout en de module blijft uit. | firmware |

## Hulpvoeding en adressering

| ID | St | Requirement | Toets |
|---|---|---|---|
| TS-AUX-01 | U | Twee identieke daisy-connectoren met AUX+, SYS_GND, RS-485, HEARTBEAT en eventueel SYNC, 1:1 doorgelust. | schematic |
| TS-AUX-02 | U | **5 V vervalt**: met 1 pin per rail haalt hij 3 modules per voedingspunt (10 modules lukt niet). | `test_5v_single_pin_chain…` |
| TS-AUX-03 | U | AUX is een gestandaardiseerde LC200-interface van 12 of 24 V met 2 pinnen per rail, volledig onafhankelijk van de DUT. Bij vergelijkbare kosten 24 V (43 tegenover 22 modules per voedingspunt). | `test_12v…`, `test_24v…`, O-13 |
| TS-AUX-04 | P | Wordt het maximum per voedingspunt overschreden, dan komt er een extra voedingspunt (bij 40 modules er minimaal twee). | `max_modules_per_feed` |
| TS-ADDR-01 | U | Adressering via STM32-UID + RS-485-discovery met afhandeling van botsingen (CRC-fout → zoekboom splitsen; na elk geldig antwoord dezelfde tak opnieuw doorzoeken vanwege driver-dominantie). Het RS-485-adres staat los van serienummer en positie. | `test_discovery…` |
| TS-ADDR-02 | U | Identieke UID's worden gedetecteerd en geven een fout. | `test_identical_uids…` |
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
