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
- **SRAM (correctie vijfde review):** tabel 2 geeft 144 KiB zonder pariteit **of** 128 KiB met pariteit.
- **Familie (correctie vijfde review):** C0 en G0 delen de Cortex-M0+-kern, SWD en de Cube-werkwijze. Startup, device
  headers en HAL-configuratie zijn per serie verschillend (ST AN5969). Ervaring is overdraagbaar, code niet één-op-één.
- **Geen uitwisselbare terugval (vijfde review, CA-71).** Beide alternatieven zijn **herontwerpopties**:
  - STM32G070CBT6 (C529338, 15 793): maar 4 USARTs, die zijn met drie armen en de systeembus al op. Een USB-UART-brug
    heeft dan geen poort meer.
  - STM32G0B1KBT6 (LQFP-32, C5270165, 267 + TR 213): andere footprint; PB10/PB11/PB14 ontbreken, dus een eigen
    pinindeling.

### 2.1 Proefindeling USART-pinnen (vijfde review, CA-71)

Mijn eerste toewijzing (USART4 = systeembus) kon niet. Op de LQFP-48 hebben **USART2_DE (AF1) en USART4_RX (AF4) allebei
PA1** (pen 12) nodig. De andere USART4_RX-pinnen (PC11, PE9) zijn in dit pakket niet uitgevoerd. Een fysiek conflict.
De indeling van ChatGPT hieronder heb ik zelf nagelopen tegen DS13560 tabel 12 (pennen LQFP48) en tabellen 13, 15 en 16
(AF):

| Functie | USART | TX (pin / AF / pen) | RX | DE |
|---|---|---|---|---|
| Arm A | 1 | PB6 / 0 / 45 | PB7 / 0 / 46 | PB3 / 4 / 42 |
| Arm B | 2 | PA2 / 1 / 13 | PA3 / 1 / 14 | PA1 / 1 / 12 |
| Arm C | 3 | PB10 / 4 / 22 | PB11 / 4 / 23 | PB14 / 4 / 26 |
| Systeembus | 6 | PB8 / 8 / 47 | PB9 / 8 / 48 | PA7 / 3 / 18 |
| RD6006 (reserve) | 5 | PB0 / 8 / 19 | PB1 / 8 / 20 | — |

- Gereserveerd: PA11/PA12 USB, PA13/PA14 SWD, PF2 NRST. PB3 als DE1 voorkomt een conflict met USB_DP op PA12
  (PA12 = USART1_DE AF1).
- USART4 is in deze indeling geen volledige vrije poort. Indien later nodig: LPUART2 TX/RX op PC6/PC7 (AF3), nog na te
  lopen.
- **Proefindeling.** Vóór de layout nog controleren: ADC-kanalen, timers (heartbeat), resetniveaus van alle I/O (een
  heartbeat- of DE-pin mag tijdens reset niet hoog worden), DMA-toewijzing, overige I/O.
- Broadcasts gaan op drie poorten tegelijk uit. Het tijdverschil tussen de armen is pas aanvaardbaar na de meting van
  TS-MCB-21.

### 2.2 RD6006 en wat Vincent al heeft (HW-006)

- **RD6006:** de geraadpleegde handleiding zegt dat TTL in deze uitvoering nog niet beschikbaar is (bron: ChatGPT,
  vijfde review; niet zelf gecontroleerd). Voorstel (P): de RD6006 en de MCB voorlopig **elk apart via USB op de pc**;
  USART5 blijft gereserveerd. Het retourpad via USB/netaarde blijft O-60.
- **Al in huis (HW-006 §1):** drie grote GoodWe-spoelen; DC-link-, elektrolytische, film- en X/Y-condensatoren;
  stroomsensoren (type en geschiktheid onbekend); scheider GHX5-32P (niet gekwalificeerd voor de hoofdstroom); een
  gekochte fancontroller (type onbekend). Alles nog ongekarakteriseerd (M-DON-1…9).
- **SATA-splitter:** geslacht van de ingang nog onbevestigd. Bij de controle ook nagaan dat **alle vijf adergroepen
  werkelijk gescheiden** zijn (geen doorverbonden RS-485 of heartbeat tussen de uitgangen).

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
- STMicroelectronics, DS13560 Rev 6, STM32G0B1xB/xC/xE datasheet: voorpagina, tabel 2 (features), tabel 9 (USART),
  tabel 12 (pennen), tabellen 13/15/16 (alternatieve functies).
- ST AN5969, migratie tussen STM32G0 en STM32C0.
- JLCPCB-componentdatabase, opgevraagd 17-12-2026 (voorraad en LCSC-nummers hierboven).
