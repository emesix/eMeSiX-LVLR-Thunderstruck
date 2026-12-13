# HW-005 — Isolatieschakelaar: condition monitoring, FMEA en karakterisatie (voorstel, 13-12-2026)

De schakelaar is **niet gekozen** (D-06). Het GoodWe-donorpart GHX5-32P (I_th 32 A) is ongeschikt (HW-001 §6).
Contactweerstanden hieronder zijn een **verkenningsbereik** (50–500 µΩ [A]), geen partdata. Model:
`src/thunderstruck/isolation_switch.py`; tests in `tests/test_precharge_isolation.py`.

## 1. Rol
Galvanische scheiding, tweepolig (O-28), **stroomloos bediend** (de MSP schakelt, C-09). Moet 278 A DC / 393 A piek gesloten
voeren en de kortsluitstroom laten passeren tot de zekering onderbreekt (I_cw, fabrikantgegevens).

## 2. Meetconcept (per pool)

| Grootheid | Methode | Rekenwaarde |
|---|---|---|
| Contactspanning (gesloten) | Kelvin-taps op beide aansluitingen, **mV-bereik** ±200 mV [A] | 14–139 mV bij 278 A over 50–500 µΩ; past ook bij 393 A piek binnen het bereik |
| Spanning over open contacten | **HV-bereik** ±30 V [A] | onderscheidt open/gesloten/twijfel (`contact_state`) |
| Dynamische overgangsweerstand | R = ΔV/ΔI tussen twee stroomniveaus, synchroon met de MSP-shunt | thermo-EMK en offset (20 µV [A]) vallen weg. Bij een eenpuntsmeting gaven ze 2 µΩ fout bij 10 A |
| Resolutie | 1 LSB van het mV-bereik / I | 0,37 µΩ bij 263 A; 9,8 µΩ bij 10 A |
| Contactdissipatie | I²R uit gemeten R en I | tot 39 W bij 500 µΩ en 278 A |
| Contacttemperatuur | geïsoleerde NTC op elke aansluiting; plausibiliteit ΔT ↔ P·R_th | R_th uit de karakterisering [V] |
| Intermitterend contact | pieken in R(t) > 3 × de lopende mediaan [A] | samplefrequentie ≥ die van de MSP-shunt (MET-001) |
| Degradatie | trend van R bij referentiestroom en -temperatuur per testcyclus | drempel na de karakterisering |
| Vastgelaste contacten | hulpcontact zegt "open", meting zegt "gesloten" (`welded_contact_suspected`) | **zonder hulpcontact niet detecteerbaar** |
| Open-contactdetectie | V_over ≈ V_bron bij een bron aanwezig | "twijfel" (deels open, vlamboog) → nooit armen |

**Dual-range-front-end.** Het mV-bereik moet de volle bronspanning overleven als de schakelaar open is: serieweerstanden in
elk ingangsbeen plus clamps, stroombegrensd zoals de TLV9064-voetnoot toestaat (≤ 10 mA, HDA2-02). De common-mode is
bipolair (AC, beide polariteiten): een INA181 (CM −0,2…26 V) is hier **niet** bruikbaar zonder verzwakking/offset [V].

## 3. De meting mag de isolatie niet ontoelaatbaar overbruggen
Elke meting over open contacten is een hoogohmige brug. Regels (voorstel):
1. **Minstens twee weerstanden in serie per been**, elk geschikt voor de volle spanning. Eén kortgesloten weerstand verdubbelt de
   lekstroom maar overbrugt niet (`test_bridge_leakage_with_one_shorted_resistor`). Met één weerstand overbrugt een kortsluiting wél.
2. Voorbeeld 2 × 1 MΩ, 22,6 V piek: 11 µA normaal, 23 µA na één fout; met de cellen uit (~100 kΩ stroomafwaarts [A]) geeft dat ≈ 2 V aan de
   afgeschakelde zijde. **Grenswaarden (i_lek, V_down) zijn beslissing D-08**: er bestaat hier geen norm die ze vastlegt,
   en ze worden niet verzonnen.
3. De meetelektronica hangt aan het MSP-domein van die pool; de **isolatie van dat domein naar SYS_GND** is een eigen
   barrière (isolator, geïsoleerde DC/DC), net als bij de LC200.

## 4. FMEA (isolatieschakelaar en monitoring)

| # | Onderdeel / faalwijze | Effect | Detectie | Maatregel | Rest |
|---|---|---|---|---|---|
| I-1 | Contactweerstand stijgt (slijtage, oxide, losse klem) | warmte, mogelijk brand (vgl. de gesmolten Finder-relais, HW-001 §7) | dynamische R-trend, NTC | derating/inhibit; vervangen | drempel na karakterisering |
| I-2 | Intermitterend contact | vlamboog, piekspanning, meetfouten | R-pieken, V-pieken | trip; inspectie | bandbreedte vs. duur van de onderbreking [V] |
| I-3 | Contacten vastgelast | geen galvanische scheiding terwijl de hendel open staat | hulpcontact ↔ meting | armen blokkeren; melding | zonder hulpcontact niet detecteerbaar |
| I-4 | Openen onder last (bedieningsfout) | vlamboog in een niet daarvoor bedoelde schakelaar | vooreilend hulpcontact → interlock zet de MSP eerst uit | part met vooreilend hulpcontact (D-06) | zonder hulpcontact: alleen bedieningsvoorschrift |
| I-5 | Meetweerstand kortgesloten | lekstroom verdubbelt | periodieke vergelijking HV-meting ↔ verwachte deling [V] | ≥ 2 in serie | — |
| I-6 | mV-ingang overbelast (open schakelaar) | verzadiging / schade | stroombegrenzing + clamps | ontwerp | spanningsvastheid VERIFY |
| I-7 | NTC open/kort | geen temperatuurbewaking | NTC-plausibiliteit (TS-THERM-04-analoog) | uit | — |
| I-8 | NTC-isolatie doorgeslagen | NTC-circuit op DUT-potentiaal | IMD/isolatietest | geïsoleerde NTC-uitvoering | type kiezen |
| I-9 | Thermo-EMK groter dan aangenomen | R-fout bij eenpuntsmeting | dynamische R | ΔV/ΔI | — |
| I-10 | Kortsluitstroom boven I_cw | contacten lassen of exploderen | — | zekeringcoördinatie (O-06/O-29) | fabrikantgegevens |

## 5. Karakterisatieprocedure (binnen de gespecificeerde bedrijfsgrenzen van het gekozen part)
Voorwaarden: part gekozen met datasheet (I_th, I_cw, mechanische levensduur, maximale contactweerstand). **Geen proeven buiten
die grenzen** en geen schakelen onder last.
1. **Visueel en mechanisch:** maatvoering, aanhaalmoment klemmen (fabrikantwaarde), hulpcontact aanwezig/vooreilend.
2. **R_contact vierdraads bij lage stroom** (labvoeding 10 A, scoop/multimeter): 5 × openen/sluiten (stroomloos), spreiding noteren.
3. **Dynamische R:** stroomstappen 2 → 10 A (labvoeding), daarna met één LC200-paar of de HiCap bij verlaagde spanning
   naar hogere stroom; ΔV/ΔI vergelijken met de eenpuntsmeting → thermo-EMK bepalen.
4. **Thermisch:** stationaire stroom op een niveau binnen I_th; ΔT van de aansluiting tegenover P = I²R → R_th.
5. **Puls:** HiCap-puls (de echte bedrijfsvorm), R en T vóór/na; bij een blijvende verschuiving > drempel: afkeur.
6. **Open-contactmeting:** bron aanwezig, schakelaar open: HV-bereik, lek over de brug meten (D-08).
7. **Herhaling** na N bedieningscycli (stroomloos), trend vastleggen. Alles per serienummer van de schakelaar.
