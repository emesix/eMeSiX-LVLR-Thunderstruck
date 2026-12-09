# ADR-0007 — LC200: modulaire mechanische en elektrische architectuur

Status: **Aanvaard** (gebruikersbesluit 09-12-2026). Uitzondering: de spanning van de hulpbus is een voorstel
(zie §5). Breidt ADR-0001 uit en vervangt daar "extern aangesloten weerstanden + twee bouten".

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
- De **banaanbussen (2 × 4 mm) bovenop worden gedragen door het frame**, met koperverbindingen naar de PCB. Er komen geen insteekkrachten op soldeerverbindingen.
- PCB en frame worden **samen parametrisch** ontworpen (zelfde aanpak als de GPU-cassette: één parameterbestand voor KiCad-maten en OpenSCAD). De definitieve maten volgen na ontvangst van de weerstanden (O-08).
- Kunststof en thermische afstand: wordt later bepaald. PETG/ABS/ASA naast een weerstand van 100 W vraagt een berekening of meting van de afstand.

## 3. Hoofdstroom
- **Een banaanbus voert alleen de stroom van zijn eigen module** (max. 26,7 A DC / 37,7 A piek, onafhankelijk van de bankgrootte; `test_per_module_current…`). Eis: een geverifieerde rating van ≥ 30 A continu en geschikt voor pulsen.
- **De gezamenlijke hoofdstroom wordt nooit doorgelust via 4 mm-banaanverbindingen.** In 1S10P loopt 200 A via **busbars** of aparte verzamelrails naar DUT en CH11. Patchkabels alleen met een aantoonbare stroomcapaciteit.

| Configuratie | R | I bij 12 V | Per module |
|---|---|---|---|
| 1S10P | 0,06 Ω | 200 A | 20 A |
| 2S5P | 0,24 Ω | 50 A | 10 A |
| 5S2P | 1,5 Ω | 8 A | 4 A |
| 10S1P | 6 Ω | 2 A | 2 A |

Opschaling (20/40 modules) kan per module. Voeding, koeling, busbars en vooral de **centrale beveiliging**
(ADR-0004) groeien mee: bij meer parallelle modules wordt de DUT-zijde de zwakke schakel.

## 4. Daisy-chain-bus
Twee identieke connectoren bovenop, 1:1 doorgelust. Voorlopige signaallijst:

| Signaal | Pinnen | Opmerking |
|---|---|---|
| AUX+ | 2 | parallel vanwege de stroom (§5) |
| SYS_GND | 2 | |
| RS485_A / RS485_B | 2 | twisted pair, terminatie alleen aan de uiteinden (schakelbaar) |
| HEARTBEAT | 1 | pulstrein, ADR-0004 |
| SYNC | 1 | optioneel, ADR-0003 |
| reserve | 2 | bijv. positie-token (§6) |

Een 2×5 IDC is goedkoop, maar platte kabel (28 AWG) heeft ~2,5 × de weerstand van 24 AWG. De connectorrating
per pin moet je verifiëren.

## 5. Hulpvoeding: 5 V houdt niet stand (rekenresultaat, `modules.py`)
Aanname: worstcase vollast van de geïsoleerde DC/DC (1 W, η 0,75) + 15 mA primair geeft **0,28 A per module bij 5 V**.
Een sprong is 15 cm 24 AWG + 2 gestoken contacten van 10 mΩ, heen en terug.

| Variant | Max. modules per voedingspunt | 10 modules: laatste module | Eerste sprong |
|---|---|---|---|
| 5 V, 1 pin/rail, 1 A | **3** | 3,73 V ✗ (min. 4,5 V) | 3,4 A ✗ |
| 5 V, 2 pinnen/rail, 3 A | 9 | 4,45 V ✗ | 3,0 A |
| 5 V, aan beide uiteinden gevoed | — | 4,71 V (0,2 V marge) | — |
| **12 V, 2 pinnen/rail, 3 A** | **22** | **11,77 V** ✓ | **1,3 A** |
| 24 V, 2 pinnen/rail, 3 A | ≥ 64 | 23,87 V ✓ | 0,7 A |

Bij 20 modules stort de 5 V-keten in: constant-vermogenlasten trekken meer stroom naarmate de spanning daalt.
**Voorstel: een hulpbus van 12 V** met geïsoleerde DC/DC 12 → 12 V (B1212S-1WR3-klasse, VERIFY) in plaats van
B0512S. Dat geeft 22 modules per voedingspunt; voor 40 modules een tweede voedingspunt. Het gebruikersbesluit
"5 V via daisy-chain" blijft staan tot je hierover beslist (O-13).

## 6. Identificatie en adressering
- **Basis (Cheap Cheap, € 0): de 96-bit UID van de STM32 + discovery via RS-485** (de master doet een binaire zoektocht door de UID-ruimte; botsingen geven CRC-fouten, dan wordt de zoekruimte gesplitst). Het adres wordt aan de UID gekoppeld; de kalibratie staat in de module zelf.
- **Fysieke positie: de opdracht "identify"** laat de module-LED knipperen, en de UI koppelt die module aan een frontpositie of label. Er zijn geen extra pinnen of isolatorkanalen nodig.
- **Optioneel: een positie-token** (TOK_IN/TOK_OUT via de reservepinnen) voor automatische volgorde. Dat kost 2 extra isolatorkanalen (~€1) omdat de MCU aan de geïsoleerde kant zit, en vraagt richting (connectoren gemarkeerd IN/OUT). Dit is niet voor V1.0.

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
Compleet Thunderstruck-instrument **≤ €500**. De licentie voor publicatie is nog open (O-14). Voor hardware
liggen CERN-OHL-S/-W voor de hand, voor firmware MIT of GPL. Geen productieorder voordat twee prototypes
elektrisch, thermisch en metrologisch gekwalificeerd zijn.
