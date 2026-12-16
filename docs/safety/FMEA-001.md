# FMEA-001 — Centrale vermogensketen na de architectuursynchronisatie (13-12-2026)

Aanvulling op SFA-001 (frame-fouten, vastgelopen cel-FET, overspanning). Dit is een **ontwerp-FMEA op modelniveau**
voor de voorgestelde MSP, het precharge-/diagnosepad, de RCM en de interlock. **Er zijn bewust geen RPN-getallen**
(ernst × kans × detectie): kansen zijn onbekend en worden niet verzonnen. Per regel: effect, detectie, maatregel,
bewijsklasse. Isolatieschakelaar: HW-005 §4.

| # | Item / faalwijze | Lokaal effect | Systeemeffect | Detectie | Maatregel | Bewijs |
|---|---|---|---|---|---|---|
| M-1 | Eén MSP-FET kortgesloten | trap blokkeert één richting niet | geen: de andere trap blokkeert | pre-arm diagnose (AC altijd, DC afhankelijk van de polariteit) | twee trappen; diagnose bij elk armen | `test_every_single_fet_fault…`, `test_dc_diagnosis…` |
| M-2 | Eén MSP-FET open | trap geleidt niet | test start niet (fail-safe) | diagnose; V_DS | — | `test_open_fault…` |
| M-3 | Gatedriver van één positie defect (FET blijft uit) terwijl de partner aan is | body-diodegeleiding, ~220 W | thermische schade binnen seconden | V_DS-trapvenster (0,2 V ↔ 0,5 V) | hardwaretrip op V_DS | `test_body_diode_conduction…` (venster), proto |
| M-4 | Gatevoeding zakt weg | lineair bedrijf, current hogging | FET-schade | UVLO | UVLO boven het R_DS(on)-specificatiepunt (TS-PROT-12) | proto |
| M-5 | Twee FET's kortgesloten (één per trap) | — | MSP blokkeert één richting niet | latent als de eerste fout niet gevonden is | diagnose bij elk armen; zekering als backup | `test_a_double_fault_can_conduct` |
| M-6 | Bypass stroomafwaarts (patchpaneel/busbar) | — | kA-foutstroom | MSP-shunt → trip | MSP onderbreekt (536–547 A piek); zekering als backup | `test_msp_interrupts…`, SOA [V] |
| M-7 | Kortsluiting stroomopwaarts van de MSP (DUT-kabel) | — | kA | — | **alleen de zekering** (ongewijzigd) | ADR-0004 |
| M-8 | MSP-TVS clampt hoger dan aangenomen | V_DS-overschrijding | FET-schade | — | TVS-karakterisering (O-39); 80 V-klasse marge | xfail-test O-39 |
| M-9 | Interlockingang onderbroken (draad, connector) | "niet ok" | uit | — | actief-hoge ok-signalen | `test_interlock_default…` |
| M-10 | Interlock zelf vast "aan" (logica-IC kort naar hoog) | — | beveiliging via de interlock vervalt | periodieke interlocktest vóór het armen (elk ingangssignaal één keer forceren) [voorstel] | onafhankelijk tweede pad: heartbeat naar de cellen stopt mee | proto |
| M-11 | Precharge-schakelaar kort | het pad voert permanent ≤ 0,34 A bij 16 V | geen gevaar bij DC; bij 230 V wel (aparte variant) | diagnose: de MSP uit, toch V_out | P-rating ≥ V²/R | `test_47_ohm_example…` |
| M-12 | Precharge-weerstand open | geen precharge/diagnose | armen geweigerd (diagnose faalt) | diagnose | — | — |
| M-13 | Ontlaadpad open | geen gedefinieerde last voor de diagnose; C blijft geladen | diagnose onbetrouwbaar | V_out vervalt niet → melding | — | — |
| M-14 | RCM-sensor defect / verzadigd | geen reststroominformatie | geen veiligheidsverlies (de IMD is primair) | zelftest met een testwinding [V] | RCM is optioneel en ondersteunend | ADR-0012 |
| M-15 | IMD-brug defect | eerste frame-fout onzichtbaar | latent | IMD-zelftest (TS-SAFE-09) | armen geweigerd | proto |
| M-16 | MSP-shunt open | stroommeting weg; vermogenspad onderbroken als de shunt in het pad ligt | fail-safe | V_DS/plausibiliteit | — | — |
| M-17 | MSP-MCU hangt | geen diagnose of meting | heartbeat → uit | watchdog / heartbeat | hardware-interlock onafhankelijk van de applicatiesoftware | proto |
| M-18 | Busbarverbinding los / hoge weerstand | lokale warmte | brandrisico | KVL-plausibiliteit "klem ↔ CH11", NTC op de busbars | aanhaalmoment, inspectie | TS-MEAS-05, proto |
| M-19 | INDUCTIVE-modus zonder eigen clamp | ½LI² in de cel- of MSP-TVS | TVS-schade | — | clamp over de spoel verplicht (ADR-0014) | `test_inductive_mode_turnoff_energy` |
| M-20 | CAPACITIVE-modus niet gemeld aan de firmware | balanscontrole meldt een valse fout (C·dV/dt) | onterechte trip of gemaskeerde echte fout | modusregistratie in het testprofiel | ADR-0014 | `test_capacitive_mode_breaks…` |

**Risicoanalyse, wijzigingen ten opzichte van SFA-001 (als de MSP wordt aanvaard):**
- 10P1S + vastgelopen cel-FET: van "bronafhankelijke beperking" naar "enkelfoutveilig via de MSP", **na fysieke kwalificatie**.
- Geaard chassis + geaarde andere pool + frame-fout: van "alleen zekering" naar "MSP-trap in die pool onderbreekt".
- Nieuw restrisico: latente MSP-fouten (M-5) en interlock vast aan (M-10). Mitigatie: diagnose en interlocktest bij elk armen.

## Aanvulling 16-12-2026: LC200 RC2-module (afsluiting ontwikkelfase)
Zelfde opzet: geen RPN-getallen. De regels gaan over faalwijzen die met de RC2-uitvoering zijn ontstaan:
- de printverdeling (ADR-0015);
- de board-to-board-verbinding (HW-016 F-1);
- de systeemkabel (HW-010 §2a, HW-016 F-2);
- de handassemblage (WI-001).

De MSP-rijen hierboven blijven voorstel (D-01 open).

| # | Item / faalwijze | Lokaal effect | Systeemeffect | Detectie | Maatregel | Bewijs |
|---|---|---|---|---|---|---|
| L-1 | B2B-contact open (CES/TSW-07 te weinig ingestoken of los) op GATE_CMD, HB_ISO of 12V_ISO | GATE_CMD trekt laag via R512; geen heartbeatflanken (HB_OK valt af); UVLO valt af | module uit (fail-safe) | HB_OK/UVLO_OK teruglezen; geen antwoord of fout via RS-485 | veilige pulls op de vermogensprint; insteekvenster 2,62–4,06 mm | `test_the_safe_pulls_are_in_place`, `test_removing_a_safety_path_element_leaves_a_safe_state`, `test_low_profile_socket_under_the_controller`, C-15 |
| L-2 | B2B-contact open op een ADC-lijn (I_ADC, V_x_ADC, NTCx_ADC) | zwevende of verkeerde meetwaarde | verkeerde meting; de trip werkt door (die zit op de vermogensprint) | plausibiliteit in de firmware (bereik, NTC open/kort, TS-THERM-04) | trip, latch en UVLO onafhankelijk van de controller (ADR-0015 #1) | `test_power_board_can_be_tested_alone_with_its_protection_active`; firmware open |
| L-3 | Kortsluiting tussen naburige B2B-pinnen (scheefstand, soldeerbrug) | twee netten verbonden | beperkt: 3V3_ISO ligt niet naast GATE_CMD; MCU-lijnen komen binnen via serieweerstanden | visuele inspectie en doorgangstest (WI-001 stap 5) | pinindeling RA-002 m2; serieweerstanden R3 | `test_3v3_is_not_next_to_gate_cmd`, `test_every_mcu_line_enters_the_power_board_through_a_resistor` |
| L-4 | Controllerprint ontbreekt, is spanningsloos of defect | geen commando's | gate uit, of de trip blijft werken | — | autonome vermogensprint (ADR-0015 #1) | `test_rc2_dfr.py`, proto |
| L-5 | MCU-uitgang drijft UV_DIV of HB-lijnen (firmwarefout) | — | kan de UVLO niet opheffen en de heartbeat niet nabootsen | — | R3-serieweerstanden 470 k op UV_DIV; de MCU luistert alleen naar de heartbeat (via R605) | `test_mcu_output_cannot_defeat_the_uvlo`, `test_mcu_only_listens_to_the_heartbeat` |
| L-6 | HEARTBEAT-ader gebroken, het stuk erachter zweeft en RS-485-verkeer koppelt in | ladingspomp ziet mogelijk schijnflanken | watchdog mogelijk ondermijnd (enkelfout) | — | HEARTBEAT als buitenste ader naast SYS_GND; R306 = 10 kΩ; DNP-C304 | HW-010 §2a; kwalificatieproef HB (HW-010 §7) |
| L-7 | HEARTBEAT kortgesloten naar RS485_A of _B | statisch of datapatroon op HEARTBEAT | HB_OK moet afvallen | — | idem | kwalificatieproef HB |
| L-8 | J303-pinout gespiegeld (P1-aanname uit een 3D-model van een ander merk onjuist) | AUX24 en HEARTBEAT op de verkeerde pinnen | schade aan PS401/U301 bij de eerste inschakeling; niet met rework te herstellen | — | **orderstop:** P1 aan een echt exemplaar controleren vóór de bestelling | HW-016 §9 |
| L-9 | Pc-voeding op de systeemkabel, of Thunderstruck-kabel in een pc-schijf | 5 V op AUX, 12 V op HEARTBEAT; of 24 V op een 5 V-ingang | niet gespecificeerd, of schade | — | label "24 V – niet voor pc", geen pc-voeding in de behuizing | HW-010 §2a, B-8 |
| L-10 | J303 mechanisch overbelast (2,80 mm overstek, kabeltrek) | soldeerbreuk, wisselend contact | heartbeat of AUX valt weg → module uit (fail-safe); communicatiefouten | discovery/PING, HB_OK | board-lock-pennen gesoldeerd (WI-001) | C-16 |
| L-11 | CES-socket oververhit bij het solderen (beperkte loodvrij-compatibiliteit) | vervormd contact, te weinig klemkracht | wisselend contact, zie L-1/L-2 | inspectie, uittrekkracht | SnPb, 325 °C, 2–3 s per pen | WI-001, C-15 |
| L-12 | LED of IC gedraaid geplaatst | rode LED (fault latched) of status onjuist | verkeerde statusindicatie aan de gebruiker | visueel bij de eerste sets | polariteitsbestand gecontroleerd tegen de CPL | `test_cpl_rotation_puts_the_cathode_on_the_cathode_copper`, C-14 |
| L-13 | Terminatie of bias (JP301–JP303) verkeerd gezet | reflecties of geen failsafe | communicatiefouten → discovery faalt → armen geweigerd | discovery, CRC-fouten | terminatie alleen aan de verre uiteinden; bias op precies één node | HW-010 §2a, HC-3 |
| L-14 | Lokale fout in BYPASS (trip, UVLO, heartbeat weg) | weerstand ingevoegd, de kring loopt door | tot 449 W in R tot de centrale afschakeling | centrale meting | **systeemniveau:** centrale afschakeling, precheck (HW-013 §4) | `steady_power_in_r`, LB |
| L-15 | Eén cel reageert niet, maar HEARTBEAT is gedeeld | per cel stoppen via de heartbeat kan niet | zonder maatregel draait de cel door op de laatste opdracht | geen antwoord via RS-485 (timeout) | **besloten (HC-1, Vincent 16-12):** de actieve test afbreken en beide gedeelde heartbeatlijnen stoppen; alle modules uit (in BYPASS: R ingevoegd, L-14). Normaal uitschakelen van een cel gaat via RS-485 | TS-PROT-11 (herzien), firmware/kwalificatie open |
