# REVIEW-002 — Onafhankelijke engineeringreview (09-12-2026)

Uitgevoerd door een aparte agent die alleen de repository kreeg, **zonder** de conclusies van AUDIT-001 of de
gebruiker. Basis: HEAD `bd95afe` + de werkboom van dat moment (bestanden veranderden tijdens het lezen). De
reviewer heeft de kernberekeningen nagerekend en correct bevonden. Disposities volgens AUDIT-001; de gebruiker
heeft de afhandeling van C1 (echte bronnen), het spanningsbereik (rev. A 16 V) en het chassis (zwevend) bepaald.

| ID | Bevinding | Dispositie | Afhandeling | Rest |
|---|---|---|---|---|
| C1 | Kortgesloten FET maakt een cel onbestuurbaar (427 W); AUDIT-001 #2 ("contactor niet nodig") was voorbarig | **ACCEPTED**, gedeeltelijk **RISK ACCEPTED** | SFA-001: in strings van ≥ 2 cellen blokkeert de seriepartner. In 10P1S alleen relevant met de auto-accu (265 W, minutenschaal) → RISK ACCEPTED met hardwaredetectie + melding; relais (€19) optioneel. Duty-limiet bij 16 V blijft firmware-only → expliciet vermeld | hardwaredetectie "stroom terwijl uit"; kwalificatie van het relais als dat gekozen wordt |
| C2a | Fout van de thermal pad (drain) naar het frame verslaat de oriëntatieregel | **ACCEPTED** | model uitgebreid (A/M/B); met een zwevend chassis veilig; TS-SAFE-07 afgezwakt tot "geen volwaardige tweede linie" | fault-injectie |
| C2b | Zekeringplaatsing: een frame-pad omzeilt een zekering in de geaarde leiding | **ACCEPTED** | zwevend chassis + hoofdzekering in DUT+; AC/polariteit → O-28 | — |
| C2c | Aarding die na het armen ontstaat | **ACCEPTED** | continue isolatiebewaking; dubbele conditie | — |
| M1 | V_c = 42 V gebruikt bij 93–290 A (datasheetpunt is 35,7 A) | **ACCEPTED, OPEN** | ADR-0004 en TS-PROT-03/04 gemarkeerd: de tests onderbouwen het gedrag bij hoge stroom niet; de minimale V_DS volgt uit de pulsanalyse (TS-PWR-05) | TVS-pulscurve + meting |
| M2 | `fuse_ok()` toetste tegen nominaal 826 A; `peak_current` gebruikte warme τ | **CORRECTIVE ACTION** | `fuse_ok` standaard tegen de worstcase (koud, 4,47 kA), met `bypass=True` voor de centrale zekering (7,3 kA); `cold` doorgegeven in de hele keten: 222 A | — |
| M3 | Thermiek tegen scope; FET bij gemiddelde stroom getoetst | **CORRECTIVE ACTION** | FET-dissipatie bij pulsstroom; bij de bovengrens van 4 mΩ wordt de configuratie geweigerd → TS-PWR-02 aangescherpt; `p_cont` = alleen met gekwalificeerde koeling; TS-PWR-03 herschreven | — |
| M4 | Coördinatie modulezekering ↔ centrale zekering niet aangetoond | **ACCEPTED, OPEN** | O-29 | combinatie verifiëren met fabrikantgegevens |
| M5 | Onzekerheidsbudget mist termen | **CORRECTIVE ACTION** | REF-drift, ADC-/VDDA-drift en eigen opwarming toegevoegd → gekalibreerd 1,6 % worstcase / 0,7 % RSS bij 20 A; offsetdrift domineert → auto-zero terwijl uit (TS-MEAS-09) | Cu-/soldeer-TCR, ADC-offsetdrift, timing |
| M6 | Topologiebewijs smaller dan de claim | **CORRECTIVE ACTION** (deels **OPEN**) | vaste offsets per kanaal in de Monte Carlo: zonder auto-zero 5/5 valse afkeur, met auto-zero uit het all-off-masker 0; oriëntatieregel gesimuleerd; afhankelijkheid van de resolutie van CH11 vastgelegd (TS-VER-07) | netwerken die niet serie-parallel zijn (nodal solver); statistiek over meer builds |
| M7 | Inconsistenties in de failsafe-keten | **ACCEPTED** | TS-PROT-11 (heartbeat door de controllersoftware gegenereerd, geen vrijlopende timer) en TS-PROT-12 (UVLO van de gatevoeding boven de volledige-enhancement-drempel); AUDIT-001 aangepast: een vastgelopen MCU in de cel wordt door de controller gezien | drempelwaarden |
| m | Geen isolatorkanaal voor SYNC | **ACCEPTED, OPEN** | O-30 (capability, F-14) | keuze isolator |
| m | Verouderde punten (O-17, TS-AUX-02, ADR-0007:73, 47 %, notatie, docstrings) | **CORRECTIVE ACTION** | gecorrigeerd | — |
| m | CH11-bereik ±400 A niet afgeleid | **ACCEPTED** | O-31: maximum 10P1S bij 16 V = 267 A; bereik en resolutie (TS-VER-07) samen kiezen | — |
| m | Requirements zonder drempel of toets (TS-SYS-05, TS-SAFE-02/03, TS-DIAG-01) | **ACCEPTED, OPEN** | drempels volgen na prototypemetingen | — |
| m | Tautologische tests | **ACCEPTED** | het zijn formuleregressies, geen bewijs; zo benoemd in deze review | — |

**Afgesloten in deze revisie:** M2 (bug), M3 (bug), M5 (model), de gecorrigeerde minors. **Niets is VERIFIED**: er bestaat nog geen hardware.
