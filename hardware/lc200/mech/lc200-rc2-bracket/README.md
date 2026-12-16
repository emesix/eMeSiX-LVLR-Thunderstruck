# LC200 RC2 — montagebracket, boormal en insert-proef (1:1, mm)

Gegenereerd met `python3 hardware/lc200/kicad/tools/bracket_rc2.py`. Niet met de hand bewerken: pas de constanten in het
script aan. Ontwerpbasis: HW-010 §11. Tests: `tests/test_bracket_rc2.py`.

![voorbeeld](preview.png)

| Bestand | Aantal | Wat |
|---|---|---|
| `lc200-rc2_frame.stl` | **1** per LC200 | frame v5, **één stuk**. Aan beide uiteinden een **klemdeel** over de volle breedte (zijwanden 0,15 mm klem op de lipranden, plafond 0,2 mm voorspanning op de lichamen). Twee **L-rails** buiten de lippen, met een **flens van 5 mm op de lip** en een gat Ø 3,4 boven elk lipgat: de lipschroeven schroeven het frame mee vast. Per uiteinde een **vierkante hals** 6 × 6 × 4 mm midden onder een **printplatform** over de volle 42 mm, met 2 × M3-smeltinsert op x 4 en 38 (staanderkolommen door beide prints) |
| `lc200-rc2_drill-jig.stl` | 1 | boormal 42 × 60 op het koellichaam: de vier lipgaten |
| `lc200-rc2_insert-coupon.stl` | 1 | proefblokje met gaten van 3,8 / 4,0 / 4,2 mm, om de juiste maat voor jouw inserts te kiezen |

## Regel
**Eén geheel, meegeschroefd (Vincent 13-12):** het frame verbindt beide uiteinden zelf; de print is geen koppelstuk.
De flenzen liggen op de lippen en de vier lipschroeven klemmen flens + lip op het koellichaam. Bij het aandraaien
drukt het plafond beide weerstanden omlaag bij de naad, zodat ze niet omhoog kunnen gaan staan.

**Ontkoppeling:** het printplatform hangt via een vierkante hals van 6 × 6 mm in het midden aan het klemdeel. De
warmteweg is ~10× kleiner dan bij een volle plaat. Met soepele aansluitdraden is de print zo goed als ontkoppeld.

**Let op, kunststof in het klempad:** onder de schroefkop kan de flens warm kruipen. Gebruik ASA of ABS (geen PETG
of PLA), en trek de lipschroeven na de eerste warme run na. Het frame raakt het koellichaam nergens (0,5 mm lucht):
de warmte gaat metaal op metaal.

## Printen
- **Materiaal:** ASA of ABS (de flens zit onder de schroefkop op de warme lip). Laaghoogte 0,2 mm, 4 wanden, 30 % infill.
- **Frame:** rechtop, met de onderkant op het bed. Supports onder de flenzen (1,25 mm boven het bed) en in de spleet
  van 4 mm onder de twee printplatforms.
- **Eerst het proefblokje.** Zet een insert in elk gat en kies de maat die strak vastzit zonder te scheuren. Is dat
  niet 4,0 mm, dan pas ik `INSERT_D` aan en genereer ik opnieuw.

## Pasproef (13-12-2026): goedgekeurd door Vincent
- Geprint: frame **v5** (21,6 g, 360 lagen; foto van de printer eerder in de sessie). v6 verschilt alleen in de
  insertposities (x 4/38 i.p.v. 8/34) en een printplatform over de volle 42 mm; v6 is nog niet geprint.
- Beide weerstanden (100 W, 1,2 Ω) liggen in het frame. De flenzen liggen op de lippen en de draadlippen steken aan
  de korte kant naar buiten (foto's 2–5).
- Foto 1 (zijaanzicht op tafel): de profielen steken onder het frame uit. Het frame raakt het vlak niet en de
  weerstanden dragen, zoals bedoeld (`LIFT`).
- Gezien op de foto's, niet gemeten: wat supportresten aan de korte kant en kleine afbrokkeling bij de binnenhoeken
  van de rails. Cosmetisch; bij de definitieve print (ASA/ABS) opnieuw bekijken.
- Niet beoordeeld in deze pasproef: inserts, klemkracht na aandraaien op het koellichaam, gedrag als het warm is
  (HW-010 §11, kwalificatie §7).

| Foto | Inhoud |
|---|---|
| [1](photos/fit-v5-1.jpg) | zijaanzicht: profielen onder het frame uit |
| [2](photos/fit-v5-2.jpg) | bovenaanzicht, draadlippen rechts |
| [3](photos/fit-v5-3.jpg) | schuin, draadlippen voor |
| [4](photos/fit-v5-4.jpg) | schuin, andere kant |
| [5](photos/fit-v5-5.jpg) | bovenaanzicht |

Foto's zonder EXIF (geen locatie- of toestelgegevens), verkleind tot 1600 px.

## Montagevolgorde (geen verstopte schroeven)
1. **Koellichaam:**
   - boormal op de plek van het paar leggen en vastklemmen;
   - door de vier gaten körnen;
   - boren met Ø 2,5 mm;
   - M3 tappen. Schroefdraadlengte ≥ 6 mm in het aluminium.
2. **Bracket op het paar:**
   - de twee weerstanden naast elkaar, lippen naar buiten;
   - het frame van bovenaf over het paar drukken (klemt op de lipranden). De draden vallen in de sleuven, de
     flensgaten vallen boven de lipgaten.
3. **Vermogensprint erop:**
   - met 4 nylon M3-afstandhouders male-female;
   - het male-eind gaat door de print in de inserts en klemt de print vast.
4. **Aansluitdraden solderen:** stukje **soepele** 2,5 mm²-litze (~20 mm, kleine bocht) **plat tegen het verticale lipje** solderen (door het gat Ø 1,8 voor de mechanische vastheid). Daarna recht omhoog naar het pad, dat precies boven het gat ligt.
5. **Unit op het koellichaam:**
   - koelpasta onder beide weerstandsvoeten;
   - 4 × M3 (2,5 mm langer dan zonder frame: flens) door de **toeganggaten in de vermogensprint**, door flens en lip;
   - na de eerste warme run natrekken.
6. **Controller:** op de female-einden van de afstandhouders, en de flatcable insteken.

Om de unit later van het koellichaam te halen: eerst de controller eraf (4 schroeven en de flatcable), dan de vier
lipschroeven.

## Aannames (in het frame als parameter)

| Parameter | Waarde | Tag |
|---|---|---|
| Paar | 6 + 15 + 15 + 6 = 42 mm, lichaam 15 × 15 × 60, lip 6 × 1,75 | MEASURED |
| Lipgaten | 44,2 × 35,7 mm (mal past) | MEASURED / afgeleid |
| Aansluitdraad | rond Ø 2 mm, ~12,5 mm lang; laatste 5,5 mm plat 0,85 × 3,75, **plat vlak verticaal**, gat Ø 1,8 in het midden (9,75 mm van het lichaam) | MEASURED |
| Draadhoogte | midden van de eindkant, z = 7,5 mm; sleuf 3 mm (Ø 2 + 2 × 0,5), aan de onderkant open | z ASSUME |
| Schroefkop | ≤ Ø 6 mm, ligt op de flens. Vrije ruimte tot het klemdeel: 0,9 mm, tot de rail: 0,35 mm | ASSUME |
| Insertgat | Ø 4,0 × 5,5 mm | ASSUME (proefblokje) |
| Onderkant vermogensprint | 27,3 mm boven het koellichaam (12,3 mm boven de ribben: luchtkanaal voor de ventilator) | PROPOSED |
