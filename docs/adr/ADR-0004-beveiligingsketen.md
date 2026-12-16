# ADR-0004 — Beveiligingsketen: overcurrent, TVS, zekering en bronbeveiliging

Status: **Aanvaard** op hoofdlijnen. Componentwaarden nog open.

## Context
Een patchfout die de weerstanden overbrugt, laat de cel de kortsluitstroom van een accu voeren. Een
uitschakeltijd van 5–10 µs is een **ontwerpdoel, geen overlevingsgarantie** (correctie van de gebruiker).
Alleen de combinatie van latency, kabelinductantie, SOA en zekeringkarakteristiek zegt iets.

## Rekenvoorbeeld (`protection.py`, alle invoer ASSUME)
12,8 V accu, R_i 5 mΩ, kabel 2 mΩ, 2 × 4 mΩ FET + 0,5 mΩ shunt, lus-L 1 µH, voorstroom 26,7 A.

| Grootheid | Waarde |
|---|---|
| Beschikbare kortsluitstroom | **826 A** |
| Tijdconstante τ = L/R | 64,5 µs (de inductantie begrenst de stijging) |
| Tijd tot trip bij 50 A | 1,9 µs |
| Ketenlatency (versterker 2 + comparator 0,5 + logica 0,1 + driver 0,1 + gate 1,0 µs) | 3,7 µs |
| **Piekstroom bij uitschakeling** | **93 A** |
| Idem met een anti-aliasfilter van 20 µs in het trippad | **289 A** |
| Clampenergie TVS (V_c 42 V), snel pad / traag pad | 6,3 mJ / 60 mJ (**V_c = 42 V geldt in de datasheet alleen bij 35,7 A**; bij 93–290 A ligt V_c hoger, waarde onbekend; REVIEW-002 M1) |
| Clamptijd | 3,2 µs |

Conclusie: **het snelle trippad moet vóór het anti-aliasfilter zitten** (of een eigen comparator op een
ongefilterd signaal krijgen). De lusinductantie is hier geen vijand maar een bondgenoot: die beperkt dI/dt.

## Worstcase (review 09-12-2026)
De 826 A hierboven is **geen worstcase**: daar is gerekend met de warme maximale RDS(on). Voor de *beschikbare*
foutstroom tellen de hoogste bronspanning en de laagste impedanties (`WORST_CASE_FAULT`, ASSUME: 14,6 V,
R_i 2,5 mΩ, kabel 0,5 mΩ, lus 0,3 µH, koude RDS(on) 0,7 mΩ).

| Fout | Pad | Beschikbare stroom |
|---|---|---|
| Weerstanden overbrugd, stroom door de cel, koud | bron + kabel + 2 FET + shunt | **2,98 kA** |
| Idem, met 3,7 µs latency en de kortere lus | — | piek **222 A** bij uitschakeling (koude τ; eerder 211 A met warme τ, REVIEW-002 M2) |
| **Externe bypass** (patchkabel over de bron of over een hele cel) | alleen bron + kabel | **4,87 kA** (nominaal 1,83 kA) |

**Een externe bypass ligt buiten elke LC200.** Geen MOSFET, shunt of comparator van een module ziet die
stroom. Alleen de **centrale bronbeveiliging** in het DUT-pad bij CH11 kan hem onderbreken. Die moet een
DC-afschakelvermogen hebben van ≥ 1,5 × 4,87 kA ≈ **7,3 kA DC** (VERIFY: zekeringklasse, bijv. MEGA/ANL is
waarschijnlijk te zwak, Class T of vergelijkbaar onderzoeken). De topologietest bij 3 A (ADR-0005) vindt
een bypass over de bron vóór het armen. Een bypass die pas tijdens bedrijf ontstaat, vangt alleen de centrale
beveiliging op.

**Aanvulling HDA-05: HiCap als afzonderlijke bron.** 16 V, ESR 2 mΩ (ASSUME, laag gekozen tot de meting, O-32):
3,64 kA door de cel (koud), 6,4 kA bij een externe bypass, piek 239 A bij uitschakeling. Op de tijdschaal van de
beveiliging is de HiCap een stijve bron (droop < 1 mV over de trip-keten, 2 % na 10 ms bij 6,4 kA); de eindige
energie (τ = RC ≈ 0,5 s, I²t ≈ 10 MA²s) geeft dus geen korting op het afschakelvermogen. Dimensionerend is de
zwaarste toegelaten bron: ≥ 9,6 kA zolang de ESR onbekend is; bij een gemeten ESR ≥ 2,8 mΩ blijft de accu
dimensionerend (7,3 kA). Bewijs via fabrikantgegevens van de zekering, geen kA-beproeving.

## Besluit
1. **Bidirectionele window-comparator** op een ongefilterd (of minimaal gefilterd) shuntsignaal → **latch** → EN van de gate driver. Reset alleen via een expliciet commando of een power cycle.
2. **Aparte gateweerstanden**: R_on groot (langzaam aan, minder dI/dt en EMI), R_off klein via een diode (snel uit). Rekenhulp: `gate_turnoff_time()`.
3. **Bidirectionele TVS over drain–drain** (SMCJ26CA-klasse, VERIFY): standoff ≥ 26 V voor 22,6 V AC-piek, clamp ~42 V. Voorlopige ondergrens **V_DS ≥ 60 V**, maar bij foutstromen van 90–290 A clampt de TVS boven 42 V. De definitieve minimumrating volgt uit de TVS-pulsanalyse (OPEN). De geselecteerde 80 V-component (componentonderzoek) is een aparte keuze, geen bewijs van die minimumrating. Houd de stray-L tussen TVS en FET minimaal: 10 nH bij 100 A in 200 ns geeft al +5 V.
4. **Zekering per module**, gedimensioneerd op de worstcase door de cel (2,98 kA → ≥ 4,5 kA DC-afschakelvermogen, VERIFY). Waarschijnlijk is dat in een module niet goedkoop te halen. Dan dient de modulezekering als brandbeveiliging en neemt de centrale beveiliging het afschakelvermogen voor haar rekening (O-06).
   **Wijziging 13-12-2026 (Vincent, prototype LC200 rev. A):** geen zekering op de print en geen individuele modulezekeringen. Eén **centrale hoofdzekering** draagt de bescherming. Hoogstroomtests met accu of HiCap wachten op de keuze en coördinatie van die zekering (HW-007 §5.3, O-06/O-29).
5. **Centrale bronbeveiliging** (TS-PROT-08; herzien 09-12-2026, AUDIT-001 #2): **hoofdzekering + handmatige DC-lastscheider** zijn vereist. Een **automatische contactor is niet vooraf verplicht**; die is alleen nodig als de SFA een enkele fout aantoont die anders niet veilig wordt. Oorspronkelijke tekst: een patchkabel die een complete cel overbrugt, ziet die cel nooit. Daarom een hoofdzekering of contactor in het DUT-pad bij CH11. De topologietest (ADR-0005) bij 3 A detecteert zo'n kortsluiting vóór het armen (CH11: V≈0, I=I_lim).
6. **Hardware-heartbeat**: EN als pulstrein via de isolator, op de cel gelijkgericht of door een monostabiel bewaakt. Een statisch niveau houdt de gate nooit aan. Default-off via gate pull-downs.

## Nog te verifiëren
SOA-curve van de gekozen FET bij ~42 V × 100 A × 3 µs, TVS-pulscurve, gemeten lusinductantie van de
patchkabels, bandbreedte en slew van de INA181A2 (VERIFY 2 µs), I²t van de zekering.
