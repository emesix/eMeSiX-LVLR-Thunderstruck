# ADR-0001 — Architectuur: tien zwevende smart load cells

Status: **Aanvaard** (gebruikersbesluit 09-12-2026). Vervangt de LVLR-PL240-architectuur.
**Uitgebreid door ADR-0007** (LC200: weerstanden, PCB, frame en banaanbussen vormen samen één zelfstandige module).

## Context
Twintig weerstanden van 1,2 Ω / 100 W zijn besteld. PL240 gebruikte acht gewogen kanalen op één
massa met vier INA228's. Gewenst is een instrument met serie- en parallelschakeling van gelijke,
onafhankelijke banken, met diagnose per bank en een onafhankelijke referentiemeting.

## Besluit
- **10 identieke cellen**, elk met 2 × 1,2 Ω parallel (0,6 Ω). ~~Extern aangesloten~~ → geïntegreerd in de LC200-cartridge (ADR-0007).
- **Back-to-back N-MOSFETs met common source** per cel. In uitgeschakelde toestand blokkeren ze beide richtingen, dus DC in beide polariteiten en AC zonder brug. Eén zwevende gate driver per cel.
- **RDS(on) ≤ 4 mΩ per MOSFET** bij bedrijfstemperatuur (ontwerpdoel). Bij 26,7 A is dat 2,85 W per FET (puls). Bij het thermische plafond van de weerstanden (18,3 A continu) is het 1,33 W per FET.
- **Kelvin-shunt van 0,5 mΩ tussen S1 en S2.** De shunt ligt op de lokale massa van het zwevende domein, dus de common-mode is ≈ 0. Een INA181A2 volstaat; een Hall-sensor zou de isolatie dupliceren die de cel al heeft.
- **STM32 per cel** (C0/G0-klasse) met de interne 12-bit ADC. De ADS1115 vervalt (860 SPS is te traag).
- **RS-485-bus** aan de primaire kant, met isolator per cel (ADR-0003).
- **Hardware-heartbeat, default-off gate drive en een vergrendelde bidirectionele overcurrent** (ADR-0004).
- **CH11**: aparte referentiemodule met een eigen geïsoleerd domein (ADR-0006).
- **Handmatig patchpanel.** Topologievalidatie vóór het armen (ADR-0005).
- ~~Vermogenspad over de print beperken tot twee bouten, met de weerstanden extern~~ → **vervangen door ADR-0007**: geïntegreerde LC200-module met 2 × 4 mm banaanbussen in het frame.

## Gevolgen
- De verificatievolgorde is verplicht: review → **2 prototypes** → test van een zwevende serieschakeling met beide → pas dan een batch van 10/20.
- Schakelsnelheid is onbelangrijk (geen hoogfrequente PWM; laagfrequente PDM/bankselectie blijft mogelijk, zie `docs/scope.md`). Trage flanken verlagen dI/dt en de inductieve pieken.
