# Systeem-BOM Thunderstruck (skelet, 09-12-2026)

**Status: onvolledig.** Alleen bedragen met een bron staan ingevuld; de rest is "TBD". Er worden **geen prijzen
geschat** zonder bron. Budgetdoel: ≤ €500 voor het complete instrument (TS-SYS-06). USD-bedragen komen uit
`research-2026-12-09.md` (momentopname, JLCPCB-prijzen).

| Groep | Item | Aantal | Bron / donor | Prijs | Status |
|---|---|---|---|---|---|
| Weerstanden | 1,2 Ω / 100 W | 20 (+1 voor een destructieve test) | **ontvangen** (12-12-2026, opdruk "100W 1.2ΩJ") | betaald (bedrag niet in de repo) | O-26 datasheet |
| Koellichaam en kast | GoodWe GW2500-NS | 1 | donor, **gedemonteerd** | €28 (gebruikersopgave) | O-27, O-34 |
| LC200-elektronica | actieve componenten per module | 10 | rev. A gekozen met LCSC-nummers (HW-002, `hardware/lc200/kicad/bom/`) | ≈ $9,2/st (research, niet herberekend) | indicatief |
| LC200 | passieve componenten, NTC-connectoren, daisy-headers, led's | 10 | rev. A, vrijwel alle JLCPCB basic | TBD | geïsoleerde NTC open (O-36) |
| LC200 | banaanbussen ≥ 32 A op de PCB (3 per module: A, B, L; HW-013) | 30 | — | TBD | O-21 |
| LC200 | PCB + assemblage (JLCPCB, 2/10/20 st) | 10 | — | TBD (setup $8,18, Extended $3,07/part) | O-07 |
| LC200 | 3D-geprint frame | 10 | eigen printer | filament TBD | O-16 |
| Centraal | busbars (2 × 10 aansluitingen + DUT-klem) | 2 | donor (koper uit de energiemeter?) | TBD | O-25 |
| Centraal | CH11-stroommeting (±400 A) | 1 | donor (shunt uit de energiemeter?) | TBD | ADR-0006 |
| Centraal | hoofdzekering + houder (afschakelvermogen ADR-0004) | 1 | — | TBD | O-06 |
| Centraal | handmatige DC-lastscheider | 1 | donor? GHX5-32P (GoodWe) **niet geschikt** bij 263 A; Santon (energiemeter) nog onbekend | TBD | O-25 |
| Centraal | isolatiebewaking (schakelbare brug) + zoemer | 1 | — | TBD (klein) | TS-SAFE-02 |
| Centraal | AUX-voeding 24 V (12 V alternatief) | 1 | — | TBD | O-13 besloten |
| Centraal | controller + display/WebUI | 1 | optioneel HF-LPB100 (GoodWe) als UART↔TCP | TBD | — |
| Koeling | fans | TBD | nog te ontwerpen | TBD | TS-THERM-05 |
| Bekabeling | patchkabels 4 mm (gekwalificeerd), DUT-kabels | TBD | — | TBD | TS-LC-08 |
| Fase 0 | relais WM686/JH-180 DC24V-200A (maakcontact, spoel 24 V / 2,4 W, waarden volgens verkooplijst) | 2 | **besteld** (27-12-2026, AliExpress) | €15,19/st (gebruikersopgave) | VERIFY, HW-017 §10.1 |
| Test | RD6006 (testbron topologietest) | 1 | aanwezig? | — | ADR-0005 |

Volgende stap: donormateriaal inventariseren (O-25) en een offerte voor 2/10/20 PCB's (O-07).
