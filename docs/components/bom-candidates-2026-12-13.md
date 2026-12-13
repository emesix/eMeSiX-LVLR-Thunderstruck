# Voorlopige BOM met componentkandidaten (sync 13-12-2026)

**Geen definitieve selectie, geen bestelling, geen prijzen.** Waar een LCSC-nummer staat, is het al in rev. A
gecontroleerd (HW-002). Nieuwe kandidaten staan als **klasse/eis**. Typenummers worden pas genoemd nadat de datasheet
en de voorraad zijn gecontroleerd (CLAUDE.md). Het budget is niet te beoordelen (C-03).

## Main Switching PCB (voorstel ADR-0011)

| Functie | Kandidaat | Eis / bron | Status |
|---|---|---|---|
| Trap-FET's (2 trappen × 2 posities × N) | IPT012N08N5 (C531199, al gecontroleerd voor de LC200) als rekenvoorbeeld, N = 8 | R_DS(on), SOA bij ~70 A/FET voor µs, body-diode V_F | kandidaat; type en N open (D-03) |
| Alternatief bij een apart koellichaam | TO-247/TO-220 80 V-klasse | montage door een PCB-uitsparing, isolatiefolie | klasse |
| Gatedriver per trap | UCC27511 (C191027, LC200) × aantal posities, of een sterkere driver | N·Q_G ontladen binnen de latency | klasse |
| Geïsoleerde voeding per trapdomein | B2412S-1WR3-klasse (C5369469, LC200) | per domein (ISO_GND_21/22) | kandidaat |
| Digitale isolator | CA-IS3742LN-klasse (C5347249, LC200) | default low | kandidaat |
| MCU per trapdomein | STM32C031K6T6 (C5456169, LC200) | ADC voor V_DS, mV, HV, NTC | kandidaat |
| Shunt retourtrap (CH11-functie) | 50–100 µΩ-klasse (ADR-0006) | ±400 A, Kelvin | klasse |
| Stroomversterker shunt | — | CM rond de sourceknoop (≈ 0 V), bipolair | open |
| Comparator / latch / interlock-AND | TLV1704 (C181596), 74LVC1G74 (C70285), 74LVC1G11 (C460526) of een bredere AND | zoals de LC200 | kandidaat |
| TVS per trap | SMCJ-klasse of array | **clamp bij foutstroom onbekend** (O-39) | open |
| Precharge-weerstand | 47 Ω / 10 W **alleen als rekenvoorbeeld** | pulsenergie, P bij permanente kortsluiting | open (D-07) |
| Precharge-/ontlaadschakelaar | kleine MOSFET of relais | DC, beide polariteiten bij AC | open |
| Koellichaam MSP | eigen aluminium plaat/profiel | CHASSIS (TS-SAFE-12), ~77 W bij 278 A (N = 8) | open |
| Isolerende thermische pad/folie | — | spanningsvastheid, R_th | open |
| RCM (optioneel) | sommatiekern om beide busbars (fluxgate- of RDC-klasse) | mA bij 280 A, één kern | open (D-05), type niet vastleggen |

## Centraal

| Functie | Kandidaat | Status |
|---|---|---|
| Isolatieschakelaar, 2-polig | DC-geschikt, I_th ≥ 278 A, I_cw tot de zekering, vooreilend hulpcontact | open (D-06); GHX5-32P **ongeschikt** |
| Hoofdzekering | afschakelvermogen ≥ 9,6 kA DC tot de ESR gemeten is | open (O-06) |
| Busbars | koper, doorsnede voor 278 A RMS + puls | donor (energiemeter?) O-25 |
| NTC's (schakelaar, busbars, MSP) | geïsoleerde uitvoering | open (O-36-analoog) |
| IMD-brug + zoemer | schakelbare hoogohmige brug | open (TS-SAFE-02) |

## LC200 (RSP), wijzigingen na HDA-002 — nog niet in het schema (D-12)
| Wijziging | Onderdelen | Status |
|---|---|---|
| CA-35 primaire LDO 4 × 100 Ω | +2 × 100 Ω 1206 (zelfde type als R403/R404) | aanvaard, uitgesteld |
| CA-33 DNP-thermische interface | mechanische reservering | aanvaard, uitgesteld |
| CA-40 RS-485-TVS / AUX-bescherming | DNP-footprints | aanvaard, uitgesteld |
