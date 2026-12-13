# ADR-0006 — CH11: onafhankelijk referentiekanaal

Status: **Open**. Er is alleen een kader; de keuze volgt na componentonderzoek.
**Sync 13-12-2026 (C-06, D-09):** voorstel om de CH11-functie onder te brengen in de retourtrap van de MSP (shunt tussen de sources, ADR-0011). ±400 A is nu afgeleid: 393 A piek bij 16 V RMS en −5 % weerstanden.

## Eisen
±400 A piek (startmotor), DUT-spanning, een eigen geïsoleerd domein, synchroon met de cellen (ADR-0003). Het kanaal
mag niet afhankelijk zijn van de celmetingen: het controleert ze.

## Te vergelijken
| | Precisieshunt + versterker/ADC | Hall (open of gesloten lus) |
|---|---|---|
| Bandbreedte | hoog (versterkerbeperkt) | open lus: tientallen kHz, gesloten lus: hoger |
| Nauwkeurigheid / drift | goed (shunt-TCR, Kelvin) | offsetdrift, hysterese |
| Verlies bij 400 A | 50 µΩ → 8 W piek, gemiddeld klein | ~0 |
| Isolatie | via het eigen domein | intrinsiek |
| Kosten | laag | middel tot hoog (gesloten lus) |

Kandidaten om te verifiëren: INA228 (uit PL240, 85 V bus, ±163,84 mV; VERIFY), een shunt van 50–100 µΩ in het
DUT-retourpad, Hall-modules van de LEM-klasse. Het **centrale beveiligingselement** (ADR-0004, besluit 5) hoort
logisch bij CH11.
