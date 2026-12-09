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
| Clampenergie TVS (V_c 42 V), snel pad / traag pad | 6,3 mJ / 60 mJ |
| Clamptijd | 3,2 µs |

Conclusie: **het snelle trippad moet vóór het anti-aliasfilter zitten** (of een eigen comparator op een
ongefilterd signaal krijgen). De lusinductantie is hier geen vijand maar een bondgenoot: die beperkt dI/dt.

## Besluit
1. **Bidirectionele window-comparator** op een ongefilterd (of minimaal gefilterd) shuntsignaal → **latch** → EN van de gate driver. Reset alleen via een expliciet commando of een power cycle.
2. **Aparte gateweerstanden**: R_on groot (langzaam aan, minder dI/dt en EMI), R_off klein via een diode (snel uit). Rekenhulp: `gate_turnoff_time()`.
3. **Bidirectionele TVS over drain–drain** (SMCJ26CA-klasse, VERIFY): standoff ≥ 26 V voor 22,6 V AC-piek, clamp ~42 V. Daaruit volgt **V_DS ≥ 60 V**. Houd de stray-L tussen TVS en FET minimaal: 10 nH bij 100 A in 200 ns geeft al +5 V.
4. **Zekering per kanaal** met een DC-afschakelvermogen van ≥ 1,5 × de beschikbare kortsluitstroom (bij 826 A: > 1,24 kA DC). Een gewone ATO-zekering voldoet daar mogelijk niet aan (VERIFY), dus MIDI/ANL- of DC-geclassificeerde types onderzoeken.
5. **Centrale bronbeveiliging** (TS-PROT-08): een patchkabel die een complete cel overbrugt, ziet die cel nooit. Daarom een hoofdzekering of contactor in het DUT-pad bij CH11. De topologietest (ADR-0005) bij 3 A detecteert zo'n kortsluiting vóór het armen (CH11: V≈0, I=I_lim).
6. **Hardware-heartbeat**: EN als pulstrein via de isolator, op de cel gelijkgericht of door een monostabiel bewaakt. Een statisch niveau houdt de gate nooit aan. Default-off via gate pull-downs.

## Nog te verifiëren
SOA-curve van de gekozen FET bij ~42 V × 100 A × 3 µs, TVS-pulscurve, gemeten lusinductantie van de
patchkabels, bandbreedte en slew van de INA181A2 (VERIFY 2 µs), I²t van de zekering.
