# Design freeze criteria (hardware rev. A)

De hardwarearchitectuur wordt niet bevroren omdat er te veel goede ideeën zijn, maar **zodra er voldoende
zekerheid is dat de hardware die ideeën aankan.** De firmwarefunctionaliteit mag later groeien.

| # | Criterium | Bron | Status |
|---|---|---|---|
| 1 | Capability review (TS-CAP-01): timers voor PDM, ADC-trigger via SYNC, gate-driver-pad bij herhaald schakelen, RS-485-bandbreedte, reserve-ADC/GPIO, testpunten, flashbudget, gecontroleerd tegen de pinout van de gekozen STM32 | CDR F-14 | OPEN |
| 2 | Isolatiebewaking (schakelbare brug) en hardware-interlock voor alle modules opgenomen in het schema | TS-SAFE-02/04 | OPEN |
| 3 | Minimale V_DS uit de TVS-pulsanalyse | TS-PWR-05 | OPEN |
| 4 | Acceptatietest van de weerstanden: R (4-draads), isolatie (binnen de datasheetgrens), L/M, thermiek | O-26, TS-EMC | OPEN |
| 5 | Eerste thermische karakterisering van het GoodWe-koellichaam (puls + continu) | TS-THERM-05 | OPEN |
| 6 | Banaanbus op de PCB gekozen (datasheet ≥ 32 A) en mechanisch maatvast met het frame | ADR-0009, O-21 | OPEN |
| 7 | Systeem-BOM binnen €500 met donormateriaal gekwalificeerd of vervangen | `docs/components/system-bom.md` | OPEN |
| 8 | Besluiten AUX 12/24 V (O-13) en CHASSIS/PE (O-24) | — | CHASSIS: **besloten (zwevend, bewaakt)**; AUX: OPEN |

Na de freeze: 2 prototypes → elektrische, thermische en metrologische kwalificatie → pas dan een batch.
