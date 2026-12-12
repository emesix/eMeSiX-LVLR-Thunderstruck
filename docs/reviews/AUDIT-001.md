# AUDIT-001 — Zelfaudit 09-12-2026, met afhandeling

Uitgevoerd door Claude (zelfaudit, dus per definitie bevooroordeeld). Afhandeling vastgesteld door de gebruiker
op 09-12-2026 en getoetst aan `docs/scope.md`. Een onafhankelijke review (aparte agent, zonder deze conclusies)
volgt als REVIEW-002.

Disposities: **ACCEPTED** (bevinding juist, wordt opgevolgd), **CORRECTIVE ACTION** (gecorrigeerd),
**RISK ACCEPTED** (risico bewust geaccepteerd en beheerst), **OUT OF SCOPE**, **REJECTED**.
**Risicoacceptatie is geen verificatie.** Een veiligheidsbevinding sluit pas als het bewijs er is.

| # | Bevinding | Dispositie | Motivatie | Resterende verificatie |
|---|---|---|---|---|
| 1 | Het GoodWe-koellichaam kan geen 2 kW continu afvoeren | **RISK ACCEPTED** | De primaire scope is puls (startmotor). 2 kW is het nominale weerstandsvermogen, geen claim van continu bedrijf. **Correctie op de audit:** die verwarde continu koelvermogen met thermische capaciteit. Adiabatisch voorbeeld: 17,3 kJ (240 A × 14,4 V × 5 s) in 3 kg aluminium geeft ≈ 6,4 K gemiddeld (met de gewogen 2,2 kg: 8,7 K, HW-001). De beperking zit eerder in de interne thermische weerstand van de weerstanden. Beheersing: TS-THERM-05…07 (karakterisering, energie- en temperatuurmanagement, inhibit "Toedeledoekie!") | thermische karakterisering; massa wegen (O-27) |
| 2 | De centrale beveiliging (≥ 7,3 kA DC) is niet begroot | **ACCEPTED (deels) — heropend na REVIEW-002 C1, opnieuw afgehandeld in SFA-001 (kortgesloten FET)** | Hoofdzekering + handmatige DC-lastscheider blijven vereist. **Een automatische contactor is niet vooraf verplicht**: volgens SFA-001 is die voor de frame-fout niet nodig. Eerst het donormateriaal inventariseren (O-25) | afschakelvermogen van de zekering; DC-rating van de Santon/lastscheider; systeem-BOM |
| 3 | Gedeelde isolatie op het koellichaam (common cause) | **ACCEPTED** | Directe montage blijft (isoleren is thermisch contraproductief). Detecteren → alle FET's uit → latch → melding/zoemer → lastscheider. SFA-001 toont modelmatig dat de toestand vóór interventie veilig is bij een zwevend CHASSIS of met inhibit vóór het armen | fault-injectie op het prototype (CHASSIS besloten: zwevend, bewaakt) |
| 4 | Het model toetst zichzelf | **ACCEPTED** | Modelbewijs en fysiek bewijs blijven gescheiden (CDR-001-regel). Fysieke verificatie zodra er componenten zijn | metingen aan 2 prototypes |
| 5 | Verouderde en tegenstrijdige documentatie | **CORRECTIVE ACTION** (CA-23) | Normale iteratie van een ontwerp dat nog geen week oud is. Gecorrigeerd: 5 V/B0512S, "extern", oude notatie, minimumrating V_DS losgekoppeld van de 80 V-componentkeuze | — |
| 6 | TVS-pulsbelasting onder foutstroom | **ACCEPTED, OPEN** | De TVS-pulsanalyse bepaalt de minimale V_DS (TS-PWR-05) | TVS-pulsanalyse + meting |
| 7 | Scope creep | **REJECTED (deels)** | Functionele optimalisatie met aanwezige hardware is toegestaan (`docs/scope.md`). Wat wel blijft: vóór de design freeze moet een capability review aantonen dat de hardware die functies niet uitsluit (CDR F-14, TS-CAP-01). Hardware-uitbreiding vraagt een onderbouwing | capability review |
| 8 | Positieve ontwerpkeuzes | **RETAIN** | massadomeinen, onzekerheidslabels, zichtbare correcties, eis van 2 prototypes, isolatie per module | — |

## Overige enkele fouten (nog uit te werken in SFA-systematiek)
| Enkele fout | Beoogde veiligheidsreactie | Status |
|---|---|---|
| Weerstand sluit naar het frame | isolatiebewaking → alle FET's uit | model (SFA-001) |
| FET kortgesloten | seriepartner blokkeert (≥ 2 per string); 10P1S bronafhankelijk: accu niet toegelaten, HiCap OPEN (HDA-04) | model (SFA-001, TS-SAFE-11) |
| MCU in de cel loopt vast | de controller ziet geen antwoord → stopt de heartbeat naar die cel → uit (REVIEW-002 M7) | concept (TS-PROT-07/11) |
| RS-485 valt weg | heartbeat-timeout → uit | concept |
| AUX valt weg | gates standaard uit | concept (TS-SYS-04) |
| Isolatiebewaking defect | zelftest; geen armen | TS-SAFE-09 |
| Externe kortsluiting | hoofdzekering | TS-SAFE-06 |
