# ADR-0007 — LC200: modulaire mechanische en elektrische architectuur

Status: **Aanvaard** (gebruikersbesluit 09-12-2026). Breidt ADR-0001 uit en vervangt daar "extern aangesloten
weerstanden + twee bouten". §5 bijgewerkt (5 V vervalt), §6 vervangen door ADR-0008. §2, §3 en §10 gewijzigd
op 14-12-2026 (besluit Vincent, HW-013: drie torens, LOAD/BYPASS, vrijgavestrategie).

## Context
Thunderstruck wordt niet ontworpen als één loadbank met tien interne kanalen, maar als **tien zelfstandige,
stapelbare LC200-modules**. De GoodWe-behuizing is het dockingstation (koellichaam, voeding, controller).
**De LC200 is het eigenlijke product**, Thunderstruck is de eerste implementatie. Het doel is publicatie als
open-source hardware, onafhankelijk van de GoodWe-behuizing.

| Product | Functie |
|---|---|
| eMeSiX-LC200 | intelligente AC/DC-belastingsmodule, 0,6 Ω / 200 W |
| eMeSiX-CH11 | onafhankelijke referentiemeetmodule (ADR-0006) |
| eMeSiX-Thunderstruck | complete loadbank: 10 × LC200 + CH11 + controller + dock |

## 1. Module
- 2 × 1,2 Ω / 100 W aluminium vermogensweerstanden parallel: 0,6 Ω, 200 W **bij gekwalificeerde koeling**.
- PCB boven of tussen de weerstanden, in een 3D-printbaar draagframe.
- Back-to-back MOSFETs, Kelvin-shunt + INA181A2, bipolaire U-meting, een eigen geïsoleerde DC/DC (ADR-0001/0002).
- **2 × NTC, één per weerstand**, plus een optionele derde voor de MOSFETs (footprint, DNP).
- Unieke module-ID en de kalibratiecoëfficiënten in het eigen flashgeheugen van de module.
- Mechanisch en elektrisch vervangbaar zonder aanpassing van andere modules.

## 2. Mechaniek
- **De weerstanden worden rechtstreeks op het aluminium gemonteerd.** Het kunststof frame heeft alleen een positionerende, beschermende en ondersteunende functie en ligt **nooit** in het thermische pad.
- **Drie 4 mm-banaanaansluitingen per module** (A = PWR_A, B = PWR_B, L = RES_LO; HW-013), elk op een **messing M6-toren** op de vermogensprint, zo lang als de tussenruimte: 10 mm (HW-014, besluit Vincent 15-12; was 20 mm). De toren draagt de bus en neemt de insteekkracht op naar de vermogensprint en de beugel. Er komen geen insteekkrachten op soldeerverbindingen. De controller rust niet op de torens. *(Was tot 14-12: twee bussen, gedragen door het frame.)*
- **LOAD/BYPASS is een statische configuratie**, spanningsloos gekozen met een standaard 4 mm-dubbelstekker op A–B. Geen relais, geen extra FET's, geen automatische topologieschakeling. De centrale precheck is verplicht (HW-013 §4, §5).
- Rond de torens op de controller komt een **3D-keepout voor geleiders**, gemeten vanaf het werkelijke metaal, inclusief montagetoleranties (optie (a), HW-013 controle 4).
- PCB en frame worden **samen parametrisch** ontworpen (zelfde aanpak als de GPU-cassette: één parameterbestand voor KiCad-maten en OpenSCAD). De definitieve maten volgen na ontvangst van de weerstanden (O-08).
- Kunststof en thermische afstand: wordt later bepaald. PETG/ABS/ASA naast een weerstand van 100 W vraagt een berekening of meting van de afstand.

## 3. Hoofdstroom
- **Een banaanbus voert alleen de stroom van zijn eigen module** (nominaal 26,7 A DC / 37,7 A piek; **maximaal 28,0 A DC / 39,6 A piek** met de weerstandstolerantie van −5 % en een koude switch, in elke configuratie en elk masker; `test_per_module_current…`, `test_cell_bound_dc_and_ac_peak`, HW-004; correctie CA-44). Eis: een geverifieerde rating van ≥ 30 A continu en geschikt voor pulsen. **Dit geldt ook voor de brug en de stapelstekker.** Beide moeten bovendien de foutpuls tot de lokale trip (±51,4 A) doorstaan (HW-013 §5).
- **De gezamenlijke hoofdstroom wordt nooit doorgelust via 4 mm-banaanverbindingen.** In 10P1S loopt 200 A via **busbars** of aparte verzamelrails naar DUT en CH11. Patchkabels alleen met een aantoonbare stroomcapaciteit.

| Configuratie (nPmS, ADR-0010) | R | I bij 12 V | Per module |
|---|---|---|---|
| 10P1S | 0,06 Ω | 200 A | 20 A |
| 5P2S | 0,24 Ω | 50 A | 10 A |
| 2P5S | 1,5 Ω | 8 A | 4 A |
| 1P10S | 6 Ω | 2 A | 2 A |

Opschaling (20/40 modules) kan per module. Voeding, koeling, busbars en vooral de **centrale beveiliging**
(ADR-0004) groeien mee: bij meer parallelle modules wordt de DUT-zijde de zwakke schakel.

## 4. Daisy-chain-bus
Twee identieke connectoren bovenop, 1:1 doorgelust. Voorlopige signaallijst:

> **Wijziging 13-12-2026 (Vincent, HW-010 §2a):** in RC2 wordt de daisy een buskabel: een SATA-voedingssplitter
> (18 AWG, 5 aders) met één connector per print. SYNC, RSV1 en RSV2 vervallen. Er blijven AUX24, SYS_GND, A, B en
> HEARTBEAT over. De tabel hieronder is de RC1-stand.

| Signaal | Pinnen | Opmerking |
|---|---|---|
| AUX+ | 2 | parallel vanwege de stroom (§5) |
| SYS_GND | 2 | |
| RS485_A / RS485_B | 2 | twisted pair, terminatie alleen aan de uiteinden (schakelbaar) |
| HEARTBEAT | 1 | pulstrein, ADR-0004 |
| SYNC | 1 | optioneel, ADR-0003 |
| reserve | 2 | niet gebruikt (positie-token vervallen, ADR-0008) |

Een 2×5 IDC is goedkoop, maar platte kabel (28 AWG) heeft ~2,5 × de weerstand van 24 AWG. De connectorrating
per pin moet je verifiëren.

## 5. Hulpvoeding: gestandaardiseerde LC200-AUX-interface (rekenresultaat, `modules.py`)
**Besluit 09-12-2026:** de 5 V-hulpbus vervalt. De AUX-interface is een **zelfstandige, gestandaardiseerde LC200-interface**,
volledig onafhankelijk van de DUT. Keuze tussen 12 V en 24 V: **bij vergelijkbare kosten 24 V** (schaalbaarheid,
distributieverlies). De prijsvergelijking B1212S tegenover B2412S volgt in de componentselectie (O-13). **Besluit van de gebruiker (O-13): 24 V**; 12 V blijft een alternatieve BOM-configuratie (zelfde SIP-4-pinning).

Aanname: geïsoleerde DC/DC op 1 W vollast, η 0,75, + 15 mA primair. Een sprong is 15 cm 24 AWG + 2 contacten
van 10 mΩ, heen en terug, minimale ingangsspanning nominaal −10 %.

| Variant | Stroom per module | Max. per voedingspunt | 10 modules: laatste / eerste sprong | 40 modules |
|---|---|---|---|---|
| 5 V, 1 pin/rail (vervallen) | 0,28 A | 2 | 3,73 V ✗ / 3,4 A | ineenstorting |
| 12 V, 2 pinnen/rail | 0,13 A | 22 | 11,77 V / 1,28 A | laatste 7,0 V ✗, 6,9 A (2 voedingspunten nodig) |
| **24 V, 2 pinnen/rail** | **0,07 A** | **43** | **23,87 V / 0,71 A** | **laatste 22,0 V ✓, 2,96 A** (bruikbare railstroom 3,7 A) |

Bij gelijk vermogen schalen de distributieverliezen met 1/V²: 24 V geeft ¼ van het verlies bij 12 V. Met 24 V
kunnen 40 modules op één voedingspunt (2,96 A).

**Stroom per rail (correctie 09-12-2026):** twee parallelle pinnen van 3 A geven theoretisch 6 A, maar de
verdeling is niet gelijk (verschil in contactweerstand). Het model rekent expliciet met de zwaarstbelaste pin
(aandeel 0,65, ASSUME) en een derating van 0,8: de bruikbare railstroom is 3 × 0,8 / 0,65 ≈ **3,7 A**
(`AuxBus.i_rail_limit`). Pinrating, aandeel en derating zijn VERIFY en ASSUME (O-15).
De connector moet de AUX-spanning dragen. 24 V is SELV en is geen probleem voor IDC/header-types.

## 7. Zelfstandig bruikbaar
Een losse LC200 werkt met alleen een AUX-voeding en een USB-RS485-adapter op één daisy-connector. De
HEARTBEAT moet dan van die adapterkant komen (bijv. van een USB-UART-pin of een kleine dongle). Zonder
heartbeat blijft de module uit, zoals bedoeld. De PCB is dezelfde voor één module en voor grote banks; de
terminatie wordt geselecteerd met een jumper of soldeerbrug.

## 8. Fijn V_DS-pad: optioneel
Resolutie is nog geen nauwkeurigheid. V1.0 heeft alleen grove V_DS-diagnose; voor het fijne pad komt er een
footprint (DNP) (TS-DIAG-03).

## 9. Projectstructuur
`hardware/lc200/kicad/`, `hardware/lc200/mechanical/`, `hardware/ch11/`, `firmware/lc200/`, `firmware/controller/`,
`docs/calibration/`, `docs/verification/`.

## 10. Budget en publicatie
Compleet Thunderstruck-instrument **≤ €500**. Licenties: zie `LICENSING.md` (CERN-OHL-W-2.0 / MIT / CC BY 4.0). Vrijgave in drie stappen
(besluit Vincent 14-12-2026, Design for Rework):
1. **Fabricagevrijgave:** 15 printsets laten produceren. Het financiële risico dat alle vijftien een modificatie nodig
   hebben wordt bewust geaccepteerd.
2. **Kwalificatievrijgave:** twee sets opbouwen en elektrisch, thermisch en metrologisch kwalificeren (HW-013 §6).
3. **Serievrijgave:** de overige dertien sets pas opbouwen na een geslaagde kwalificatie.

Elke stap vraagt een expliciete opdracht.

*Stand 16-12-2026:* stap 1 (fabricage, LC200 RC2) heeft GO onder voorbehoud van de JLCPCB-acceptatie. De
geplande besteldatum is **16-01-2027**. De bestelling zelf vraagt nog de expliciete opdracht van Vincent (HW-016 §9).
