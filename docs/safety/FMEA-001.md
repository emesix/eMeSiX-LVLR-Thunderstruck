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
