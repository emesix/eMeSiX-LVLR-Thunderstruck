# ADR-0003 — Communicatie en synchronisatie van 11 meetkanalen

Status: **Voorgesteld**. RS-485 en de synchronisatie-eis zijn een gebruikersbesluit; de syncmethode is nog open.

## Context
In de eerste review stond "lokale P volstaat". De gebruiker heeft dat gecorrigeerd: bij een dynamische
startmotorbelasting moeten Σ I_cel en I_CH11 op **hetzelfde tijdstip** te vergelijken zijn. Dat is de
meetbalans, en de reden voor een elfde kanaal.

## Besluit (vast)
- Een RS-485-bus aan de primaire kant (`SYS_GND`), met één transceiver per module aan de primaire kant.
- Isolator per cel met **4 kanalen**: TX en DE van MCU naar bus, RX en HEARTBEAT van bus naar MCU. DE moet over de isolatiebarrière omdat de transceiver aan de primaire kant zit.
- Gesynchroniseerde sampling van alle 11 kanalen.

## Opties voor synchronisatie (open, O-04)
| Optie | Werking | Skew (orde) | Kosten |
|---|---|---|---|
| A. Broadcast sample-trigger | De master stuurt een broadcastframe. Elke node start op het stopbit (UART-RX-interrupt). | µs-orde (interruptjitter + isolatorvertraging) | 0 |
| B. Heartbeat als tijdbasis | De heartbeat-pulstrein (ADR-0004) is ook de klok: elke node telt flanken en samplet op flank N. | sub-µs (isolatorskew) | 0, maar koppelt safety en meting |
| C. Tijdstempels | Elke node stempelt met een lokale timer; de master corrigeert offset en drift met periodieke syncframes. | µs, achteraf | 0, wel meer firmware |

**Besluit 13-12-2026 (Vincent):** geen SYNC-ader. Synchronisatie via **A + C** (trigger en tijdstempel) over RS-485 (HW-010 §2a).

Voorlopige voorkeur was: **A + C** (trigger en tijdstempel). B is elegant, maar maakt de watchdog afhankelijk
van de eisen aan de meting. Een storing in de ene functie mag de andere niet beïnvloeden. Te kwantificeren:
fasefout bij 50 Hz (1 µs ≈ 0,018°, verwaarloosbaar) en bij starttransiënten (dI/dt van de startmotor
meten).

## Gevolgen
- Het CH11-protocol gebruikt dezelfde trigger.
- Het registeroverzicht (`sample_timestamp` in µs) blijft zoals in de brief.
