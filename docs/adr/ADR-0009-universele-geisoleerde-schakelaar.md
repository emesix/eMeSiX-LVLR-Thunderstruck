# ADR-0009 — Universal Isolated AC/DC Switch

Status: **Aanvaard als architectuur** (gebruikersbesluit 09-12-2026). Alle hardwarelimieten zijn VERIFY.
#3 en #4 gewijzigd op 14-12-2026 (besluit Vincent, HW-013).
Referentiemodel: `src/thunderstruck/switch_platform.py`, tests: `tests/test_switch_platform.py`.

## Context
De schakel- en meet-PCB heeft zelfstandig bestaansrecht. 0,6 Ω en 200 W zijn eigenschappen van de
**LC200-cartridge**, niet van de PCB.

| Laag | Product | Inhoud |
|---|---|---|
| Platform | **eMeSiX Isolated AC/DC Switch** | back-to-back MOSFETs, Kelvin-shunt, U/I/T-meting, lokale beveiliging, geïsoleerde voeding, RS-485, ID |
| Cartridge | **LC200** | switch-PCB + 2 × 1,2 Ω / 100 W + frame + koelinterface |
| Cartridge | **Custom Load** | switch-PCB + willekeurige externe belasting binnen de limieten |
| Instrument | **Thunderstruck** | 10 × LC200 + CH11 + controller + dock |

## Besluit
1. **Ontkoppeling.** De firmware en het kalibratierecord bevatten een **belastingsprofiel** (R, P_cont, tolerantie). Er zitten geen weerstandswaarden in de code of op de PCB. Het profiel hoort bij het serienummer (ADR-0008).
2. **Configureerbare belasting binnen gekwalificeerde limieten.** `check(load, rating)` bepaalt de envelope. **Violations** blokkeren de configuratie, **limits** beperken het gebruik:

   | Limiet van de schakelaar | Waarde | Status |
   |---|---|---|
   | Spanning | 16 V DC beide polariteiten / 16 V RMS AC | REQ |
   | Stroommeetbereik | ≥ 50 A | REQ (TS-PWR-01) |
   | Contact (op de PCB geschroefde 4 mm-bus) | 32 A nominaal × 0,8 derating = 25,6 A | VERIFY / ASSUME |
   | RDS(on) warm | ≈ 2,0 mΩ (IPT012N08N5, gelezen uit de grafiek) | VERIFY |
   | FET-dissipatie continu | 3 W per FET | ASSUME |

   Gevolg voor de LC200: geen violations. Wel twee limits: op 16 V vraagt de laagste weerstand (0,57 Ω, −5 %) 449 W, dus **duty-beperkt tot 44,5 %**, en die limiet wordt alleen door de firmware bewaakt. En 28 A RMS ligt **boven de gederate contactrating**, dus **pulskwalificatie** van de bus is nodig (F-05). Een eigen belasting van 0,2 Ω wordt geweigerd (80 A > meetbereik).
3. **Banaanbussen op messing M6-torens** (HW-013, 14-12): een 4 mm-bus met geleidende contactschouder op een toren
   van 10 mm (HW-014, besluit Vincent 15-12; was 20 mm). De toren staat op een koperen contactvlak van de vermogensprint. **Nominaal ≥ 32 A**, plus de foutpuls tot
   de lokale trip. De rating moet uit de datasheet van een concreet part blijken (VERIFY, O-21). Toren en beugel nemen
   de insteek- en trekkrachten op; de PCB draagt alleen de klemkracht van de toren.
4. **Kelvin-spanningsmeting aan de voet van de toren**: aparte sense-sporen vanaf het contactvlak op de vermogensprint
   (VS_A, VS_B, VS_DA).
   - Toren, bus, stekker en brug vallen **buiten** de lokale U-meting. Diagnose gaat via vergelijking met CH11.
   - **De contactweerstand wordt apart gekwalificeerd:** de spanningsval over de volledige stroomverbinding
     (pad–toren–bus–stekker, inclusief brug en stapelstekker), TS-DIAG-01, HW-013 §6.
   - *(Was tot 14-12: meting vanaf de contactkraag.)*
5. **Vermogenspad gedimensioneerd** op contactweerstand, koperverliezen, stroomconcentratie rond de kraag en de vias, en temperatuurstijging. Verificatie: thermische simulatie en IR-meting op het prototype (F-05).
6. **Geen extra interne bekabeling**, tenzij die mechanisch of elektrisch noodzakelijk is.

## Gevolgen
- Er wordt **één PCB** ontworpen en gekwalificeerd. De LC200 is de eerste cartridge.
- De AUX-spanning is 24 V (O-13); 12 V is een alternatieve BOM-configuratie op dezelfde PCB (zelfde SIP-4-pinning, `docs/components/`).
- De belastingslimieten worden pas definitief na de kwalificatie van twee prototypes.
