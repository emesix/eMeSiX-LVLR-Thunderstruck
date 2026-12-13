# MET-001 — Meetketenoverzicht (13-12-2026)

Overzicht van alle meetkanalen: bestaand (LC200 rev. A, DS-gecontroleerd waar vermeld) en voorgesteld (MSP).
**[DS]** = fabrikantdatasheet gelezen (bron), **[B]** = berekend met test, **[A]** = aanname, **[V]** = te verifiëren,
"—" = nog niet bepaald (bewust leeg gelaten; geen verzonnen specificaties).

## 1. Kanalen

| Kanaal | Bereik | Resolutie | Nauwkeurigheid | Bandbreedte | Sample / sync | Kalibratie | Detectielimiet | HW-beveiligingsdrempel |
|---|---|---|---|---|---|---|---|---|
| LC200 I (shunt 0,5 mΩ + INA181A2) | ±62 A nominaal [B] | 32,2 mA/LSB [B] | ongekalibreerd ≈ 5 % bij 20 A, gekalibreerd 1,6 % wc [B] (TS-MEAS-08) | INA181A2 210 kHz [DS SBOS793H] | STM32-ADC, sync via broadcast (ADR-0003, O-04) | per serienummer (ADR-0008) | ~offsetdrift; auto-zero bij FET's uit (TS-MEAS-09) | ±49,0…±53,8 A (hoeken) [B] |
| LC200 knooppunten V_A, V_DA, V_B | ±30 V [B] | 16,6 mV/LSB [B] | delertolerantie [V] | anti-alias [V] | idem | idem | — | — |
| LC200 grof V_DS | ±30 V | 0,73 mΩ/LSB bij 20 A [B] | — | — | idem | — | defect/geen defect | — |
| LC200 NTC × 2 (+1 DNP) | — | — | type open (O-36) | traag | laag | — | — | firmware |
| MSP absolute stroom (shunt tussen de sources van de retourtrap; CH11-functie, C-06) | ≥ ±400 A (393 A piek [B]) | — | — | ≥ die van de cel, voor de trip | sync met de cellen | referentie voor het hele instrument | moet 3 A van de topologietest met σ ≈ 40 mA oplossen (TS-VER-07) | voorbeeld 450 A [A] |
| MSP V_in / V_out per pool | ±30 V | als LC200 | — | — | sync | — | — | arm-check DC/RMS/piek (TS-SAFE-10) |
| MSP V_DS per trap (differentieel) | ±30 V **en** een aan-toestandvenster 0…1 V | — | — | — | sync | — | aan ≤ 0,20 V, body-diode ≥ 0,5 V [A] | trip bij body-diodegeleiding |
| Isolatieschakelaar mV (per pool) | ±200 mV [A] | 98 µV/LSB → 0,37 µΩ bij 263 A [B] | thermo-EMK 20 µV [A] → dynamische R | — | **synchroon met de MSP-shunt** (ΔV/ΔI) | nulpunt bij stroom 0 | ~10 µΩ bij 10 A | — (diagnose) |
| Isolatieschakelaar HV (per pool) | ±30 V | 14,6 mV/LSB [B] | — | — | sync | — | open/gesloten/twijfel | armen geweigerd bij "twijfel" |
| RCM (optioneel, één kern om beide busbars) | mA-bereik [A] | — | relatieve fout ≤ 2,1·10⁻⁵ voor 6 mA bij 280 A [B] | — | continu | met een testwinding [V] | — | interlock `rcm_ok` |
| IMD (schakelbare brug, TS-SAFE-02) | isolatieweerstand | — | — | periodiek | pre-arm + continu | zelftest met een bekende weerstand (TS-SAFE-09) | drempel open | interlock `imd_ok` |
| NTC's MSP / busbars / schakelaar | — | — | geïsoleerde uitvoering | traag | laag | — | — | hardwarecomparator `temperature_ok` |

## 2. Synchronisatie
Alle stroom- en spanningskanalen die samen in één vergelijking staan (KCL/KVL, P = U·I bij AC, dynamische
contactweerstand ΔV/ΔI) moeten op dezelfde trigger samplen (ADR-0003). De MSP doet mee aan dezelfde broadcast-trigger als de cellen.
De skew wordt gemeten op het prototype (O-04).

## 3. Meetonzekerheid: bijdragen per kanaal (op te stellen)
Stroom: shunttolerantie en -TCR, INA-gain en -offset, REF-offset, ADC-offset/-gain, Cu/soldeer-TCR in het Kelvin-pad
(TS-MEAS-08). Contactweerstand: mV-offset, thermo-EMK, skew U↔I, shuntonzekerheid. RCM: positiegevoeligheid, DC-verzadiging,
temperatuurdrift. Alleen de stroom van de cel is gekwantificeerd (`uncertainty.py`).

## 4. Milliampère-reststroom bij 263–280 A
- 6 mA op 280 A betekent 93 dB dynamisch bereik en ≤ 2,1·10⁻⁵ relatieve fout. **Aftrekken van twee absolute sensoren
  werkt niet** (0,1 % mismatch = 280 mA schijnreststroom).
- Alleen een sommatiekern om beide geleiders, met de geleiders vast en symmetrisch in de kern; DC-verzadiging en positiefout bepalen
  de haalbare limiet [V].
- In het zwevende systeem ziet de RCM de eerste fout **niet** (ADR-0012). IMD ≠ RCM ≠ RCD.

## 5. 230 V
Aparte variant, niet gevalideerd. Geen enkel kanaal hierboven is voor 230 V ontworpen.
