# HW-012 — LC200 RC2: board-to-board met lange pinnen en een bottom-entry-socket (14-12-2026)

Status: **beoordeling en eenvoudige 3D-proefpassing**, geen ontwerpwijziging uitgevoerd. *(16-12, HW-016 §10: de BCS-`-PE-BE` past niet op het gatenpatroon (staarten op 0,30"). Gekozen is de terugval uit §4: een low-profile socket (Samtec CES-1xx-01-S-D) aan de onderzijde van de controller met TSW-1xx-07 op de vermogensprint. Posities en gaten ongewijzigd.)* Aanleiding: RA-002 B1 (de
IDC-ribbon tussen J701 en J702 kan zo niet). Voorstel van Vincent (PR #3, 14-12):
- een female socket **bovenop** de controller;
- lange male pinnen vanaf de vermogensprint, **door** de controller heen;
- beide componentzijden naar boven;
- geen flatcable meer, zodat er maximale luchtstroming tussen de printen is;
- de elektrische interface blijft gelijk.

## 1. Oordeel
**Goed idee, technisch haalbaar, en beter dan IDC.** Er zijn twee voorwaarden:
1. **De kolom past niet als één 2×13.** Op de huidige vaste geometrie (R1-ringen, draadpads, FET-pockets, M6-pads,
   PS401 en U301 bij de barrière) is er geen enkele plek voor een rechte 2×13. Ook niet als J102 verhuist, want dan
   blokkeert PS401. **Gesplitst in 2×7 + 2×6 past het wel**, naast elkaar in de linkerstrook (§3).
2. **Uitlijning:** een post van 25,9 mm met de toegestane scheefstand van 2° kan aan de top 0,9 mm uit het lood staan.
   Een geprinte pin-geleider (kam) of een uitlijnmal bij de montage is nodig (§4).

## 2. Onderdelen (Samtec; bron: productpagina's en prints, gelezen 14-12)
| Rol | Onderdeel | Feit | Status |
|---|---|---|---|
| Socket op de controller | **Samtec BCS, optie `-PE-BE`** (pass-through, bottom entry) | Through-hole. Tiger Claw dual-wipe. Lichaam 7,37 mm hoog. 4,6 A per contact, −55…+125 °C (DigiKey-listing). Varianten `-TE` top, `-DE` dual, `-PE` pass-through, `-HE` haaks, `-BE` bottom entry (print). Leverbaar van 1 tot 50 posities per rij, dus 2×7 en 2×6 bestaan in de reeks. | print gelezen. **Insteekdiepte en footprint van `-PE-BE`: VERIFY** (staan in een tabel/footprint die niet als tekst leesbaar was). |
| Pinnen op de vermogensprint | **Samtec TSW, lead style `-20`** (2×n) | Vierkante post 0,64 mm. Kunststof 2,54 mm. **Post "C" = 25,91 mm** (−19: 20,83; −21: 30,99). Scheefstand max. 2°. | print gelezen (tabel 1). Staartlengte: VERIFY. |
| Prijs/voorraad | BCS-113-L-D-PE bij DigiKey | $4,79 (1 st) / $4,07 (10 st) / $3,46 (100 st), fabrieksvoorraad 391, levertijd 2 weken | momentopname 14-12. De `-PE-BE`-prijs en TSW-20-prijs: VERIFY. |
| JLC/LCSC | BCS-113-L-D-PE-BE (C6131541), TSW-113-xx | Wel bekend bij JLC, voorraad 0. | Beide zijn THT: handmatig solderen, zoals de huidige box-headers. |

De Würth WR-PHD-socket uit het voorstel (61030421821) is **niet** gekozen: de datasheet noemt geen bottom entry.

Bronnen: [Samtec BCS](https://www.samtec.com/products/BCS), [Samtec TSW](https://www.samtec.com/products/tsw),
[DigiKey BCS-113-L-D-PE](https://www.digikey.com/en/products/detail/samtec-inc/BCS-113-L-D-PE/1100208). De
Samtec-prints zelf zijn als vertrouwelijk gemerkt en staan daarom niet in de repo.

## 3. Maten en plaats
- **Insteekdiepte** (`stack_study.b2b_engagement`, `test_bottom_entry_pins_reach_into_the_socket`):
  - kunststof 2,54 + post 25,91 − tussenruimte 20,0 (HW-013, 14-12) − controllerprint 1,6 = **6,85 mm in het
    socketlichaam** van 7,37 mm. De tip blijft 0,52 mm onder de bovenkant.
  - Lead style −19 komt maar 1,77 mm boven de controller uit, dus te kort. Met −21 steekt de pin boven de socket uit.
  - Bij ±0,5 mm stapeltolerantie wordt de insteekdiepte 6,35–7,35 mm. Bij −0,5 mm komt de tip gelijk met de bovenkant.
    De tussenruimte moet daarom uit de metalen torens komen. De minimale insteekdiepte van de BCS is VERIFY.
- **Plaats** (`b2b_fit.py`, `test_b2b_fit.py`): de kolom moet helemaal onder de celhelft van de controller zitten
  (y ≥ 40) en vrij blijven van alle vaste keep-outs.
  - Een 2×13 past nergens.
  - Een **2×7 + 2×6 past naast elkaar in de linkerstrook**: x 1,2–6,3 en 8,2–13,3, y 40,7–58,5, beide in de
    lengterichting.
  - Daar staan nu signaalonderdelen (bijv. U201). Die moeten toch verhuizen: RA-002 M3 wil de INA naast de
    Kelvin-pads.
- **Hoogte:** de socket (7,37 mm) op de controller is lager dan de SATA-connector met stekker (10 mm ASSUME), dus het
  hoogtebudget verandert niet. *(15-12, HW-014 §3 en §7: tussenruimte 10 mm, vastgesteld; nodig is een TSW met post-lengte C 15,91 mm,
  venster 13,56–15,93 mm. De lead style volgt uit de TSW-print: VERIFY. TSW-20 past dan niet meer.)*
  - Onder de controller hangt niets meer: geen box-header van 9,2 mm, geen stekker, geen kabel.
  - De pinstaarten steken ~3 mm onder de vermogensprint uit (VERIFY). Daaronder is 12,3 mm vrij.
- **Isolatie:** alle 26 signalen zijn celdomein. De kolom zit helemaal onder de celhelft, dus geen SYS-koper
  erboven of eronder. Daarmee is RA-002 M1 ook opgelost.

![Bottom-entry: 2×7 + 2×6 pinnen door de controller](img/hw012-fit-be_iso.png)
![Zijaanzicht](img/hw012-fit-be_side.png)

*Proefpassing in OpenSCAD:*
- het geprinte frame;
- beide printen als STL uit KiCad;
- de vermogensprint is de werkkopie, nog niet gerouteerd;
- de controller met de huidige plaatsing, dus de socket overlapt nu nog onderdelen.

Ter vergelijking de huidige IDC-variant met J701 op de vermogensprint (de stekker en de kabel zijn niet getekend):

![IDC](img/hw012-fit-idc_iso.png)

## 4. Vergelijking
| | IDC-ribbon (nu) | Bottom-entry pinnen (voorstel) |
|---|---|---|
| Past geometrisch | **nee** (B1: 17 mm verspringen, J102 in de weg) | ja, als 2×7 + 2×6 |
| Luchtstroom tussen de printen | box-header 9,2 mm + stekker + kabel in de spleet | alleen 26 dunne pinnen |
| Omgekeerd insteken | kan, en is veilig (RA-002) | kan niet: vaste geometrie |
| Isolatie (RA-002 M1) | ribbon onder de SYS-helft | helemaal onder de celhelft |
| DfR: los testen (HW-008) | stekker los | controller recht omhoog trekken. De vermogensprint heeft dan 26 blote pinnen: handig voor testklemmen. Voor de controller alleen: een korte male header van onderen in de socket steken. |
| Onderdelen per set | 2 box-headers, 1 kabel, 2 IDC-stekkers | 2 pinheaders + 2 sockets |
| Risico | kabelbreuk, aderkortsluiting (RA-002 m2) | uitlijning van 0,9 mm tip, pinnen kunnen buigen bij hanteren |

Terugvaloptie als de BCS niet leverbaar is: dezelfde lange pinnen in een gewone 2×n female header **aan de onderkant**
van de controller. Dat gebruikt standaardonderdelen. Het kost alleen een socketlichaam van ~8,5 mm in de spleet, en de
post moet dan korter zijn (VERIFY).

## 5. Wat er nodig is (geen bestelling)
1. **Besluit Vincent:** bottom-entry, gesplitst in 2×7 + 2×6, in de linkerstrook.
2. **Footprint en insteekdiepte** van BCS-1xx-L-D-PE-BE uit de Samtec-footprint/tabel. Dit valt onder de release-gate
   van connectorfootprints (HW-011 §5).
3. **Pinmapping 26 → 14 + 12.** De netten blijven gelijk. Daarbij RA-002 m2 meenemen: 3V3_ISO niet naast GATE_CMD.
4. **Pin-geleider:** geprinte kam op halve hoogte. Of de MTSW-variant van Samtec, waarvan je het kunststof langs de
   pin kunt verschuiven; de lengtes daarvan zijn VERIFY.
5. **Proefstuk:** vóór de printbestelling 1 set BCS + TSW-20 kopen, en die met de stack-mock-up (RA-002 §5) passen.

## 6. Uitwerking in RC2 (14-12)
- **Pinmapping 26 → 14 + 12** staat in `lc200_rc2.STACK_PINOUT` / `STACK_SPLIT`:
  - J701A/J702A = 1–14 (voeding, gate en status);
  - J701B/J702B = 15–26 (metingen en NTC's);
  - **3V3_ISO zit niet naast GATE_CMD** (RA-002 m2; `test_3v3_is_not_next_to_gate_cmd`).
- **Plaats** (beide printen gelijk, pin 1): A (2,4 ; 42,0), B (8,6 ; 44,5); `config_modes.B2B`.
- **Footprint controller:** voorlopig de PinHeader-footprint, zodat het gatenpatroon gelijk is aan dat van J701x.
  - De PinSocket-footprint spiegelt pin 2 en is daarom niet gebruikt.
  - Oriëntatie van pin 1 bij BCS-BE: **VERIFY** met de Samtec-footprint (release-gate HW-011 §5).
- **In de STL-set** (HW-013 §10) zijn TSW-pinnen en BCS-lichamen VOORLOPIGE blokken uit de maten van §3 (VERIFY).
