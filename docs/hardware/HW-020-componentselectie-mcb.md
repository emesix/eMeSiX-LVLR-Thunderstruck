# HW-020 — Componentselectie hoofdcontroller (MCB), deel 1: kern (17-12-2026)

**Status: VOORSTEL (P).** Werkt de voorlopige keuzes uit van HW-019: een RS-485-segment per arm (O-67), een systeembus
(RS-485 #2), meetband 10 kHz gekalibreerd en 100 kHz als ontwerpdoel (O-65), plus de vier extra's. Vincent kan elk
daarvan omgooien. Voorraad: JLCPCB-API op 17-12-2026. **Voorraad verschuift dagelijks: opnieuw ophalen vlak vóór de
bestelling.** Aantal MCB's: 2 prototypes + 1 reserve (ASSUME, bestelbesluit Vincent).

## 1. Ontwerpregel: hergebruik van de LC200 RC2

Waar de MCB dezelfde functie heeft als de LC200, nemen we hetzelfde onderdeel. Dat zijn minder BOM-regels, een bekende
footprint en geen dubbel uitzoekwerk. Datasheetcontroles van de LC200-fase blijven geldig voor dezelfde toepassing.

| Functie | Onderdeel | LCSC | Voorraad | Herkomst |
|---|---|---|---|---|
| RS-485-transceiver (arm A, B, C, systeembus: 4×) | SP3485EN-L/TR | C8963 | 353 250 (basic) | LC200 U302 |
| 3V3-LDO (lokaal, kleine stroom) | TPS70933DBVR | C89347 | 110 427 | LC200 U402 (stroom van de MCB-voedingsboom eerst uitrekenen) |
| Geïsoleerde DC/DC (voeding van een geïsoleerde systeembusdriver, indien nodig) | B2412S-1WR3 | C5369469 | 4 275 | LC200 PS401 |
| Passieven 0603 (1 k, 10 k, 120 Ω, 390 Ω, 100 nF, …) | zoals LC200 | zie LC200-BOM | — | LC200 |

## 2. MCU: STM32G0B1CBT6 (voorstel)

| Eis (HW-017, HW-019) | STM32G0B1CBT6 (DS13560 Rev 6) |
|---|---|
| 3 RS-485-segmenten + systeembus + RD6006-link | **6 USARTs, alle met hardware Driver Enable** (tabel 9) + 2 LPUARTs |
| USB naar de PC (N-3) zonder extra brugchip | **USB 2.0 FS device, crystal-less** (voorpagina) |
| Heartbeats, STOP, interlockteruglezing, zoemer, ventilatortacho, trigger | **44 GPIO's** in LQFP-48 (tabel 2) |
| AUX-meting, temperatuur | 12-bit ADC, 0,4 µs, 14 + 3 kanalen (tabel 2) |
| Firmware en golfvormbuffer niet op de MCB (die zit op de meet-piggyback) | 128 KB flash, 144 KB SRAM (tabel 2) |
| Zelfde familie als de LC200 (STM32C031, Cortex-M0+) | Cortex-M0+, zelfde HAL, SWD en toolchain |
| Reserve | 2 FDCAN (een latere CAN-systeembus blijft mogelijk) |

- **LCSC C2847904, 1 178 op voorraad** (expand). Ruim genoeg voor 3 stuks, maar geen grote buffer.
- **Terugval:** STM32G0B1KBT6 (LQFP-32, C5270165, 267 + TR 213), minder GPIO's; of STM32G070CBT6 (C529338, 15 793),
  zonder USB en dan met een USB-UART-brug.
- **Toewijzing (voorstel):** USART1/2/3 = arm A/B/C, USART4 = systeembus, USART5 = RD6006 (koppelvorm VERIFY), USART6
  reserve. Broadcasts gaan op drie poorten tegelijk uit; het restverschil (µs) valt binnen de tijdstempelcorrectie van
  ADR-0003 en wordt gemeten (TS-MCB-21).

## 3. Nog te kiezen in deel 2
- **Voedingsboom:** 24 V → 5 V/3V3 (buck), stroombudget MCB + heartbeatbuffers + zoemer.
- **TVS op de 24 V-ingang:** V_RWM ≥ 26,4 V (bovengrens AUX, CA-50). De SMAJ15A van de LC200 zit daar achter een lagere
  spanning en is hier **niet** bruikbaar (stand-off 15 V).
- **Schakelbare zekering per module/arm:** high-side switch of eFuse met teruglezing (24 V, ~0,55 A per arm, HW-010 §2a).
- **Heartbeatbuffers en interlock-AND:** logica uit één familie, default laag (TS-MCB-01/02).
- **SATA-connectoren op de MCB:** het geslacht hangt af van de gekochte splitter (ingang mannelijk of vrouwelijk).
  **Controleren tegen de echte kabel** voordat de footprint vastligt.
- **STOP, trigger-BNC (geïsoleerd in het paneel), zoemer, tacho-ingang.**
- **Voorraad van alles opnieuw ophalen** en vastleggen als snapshot, zoals bij de LC200 (`bom_rc2.py`).

## 4. Bronnen
- STMicroelectronics, DS13560 Rev 6, STM32G0B1xB/xC/xE datasheet: voorpagina, tabel 2 (features), tabel 9 (USART).
- JLCPCB-componentdatabase, opgevraagd 17-12-2026 (voorraad en LCSC-nummers hierboven).
