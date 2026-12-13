# LC200 RC2 — montagebracket, boormal en insert-proef (1:1, mm)

Gegenereerd met `python3 hardware/lc200/kicad/tools/bracket_rc2.py`. Niet met de hand bewerken: pas de constanten in het
script aan. Ontwerpbasis: HW-010 §11. Tests: `tests/test_bracket_rc2.py`.

![voorbeeld](preview.png)

| Bestand | Aantal | Wat |
|---|---|---|
| `lc200-rc2_yoke.stl` | **2** per LC200 | kopbeugel v3. **Klemdeel** omsluit beide weerstanden over de volle breedte, met licht schuine zijwanden (0,15 mm klem onderaan) die ze tegen elkaar drukken, en sleuven voor de draden. Daarboven een **vernauwing** (12 × 2,5 × 4 mm), en daarboven weer een breed **printplatform** met 2 × M3-smeltinsert |
| `lc200-rc2_drill-jig.stl` | 1 | boormal 42 × 60 op het koellichaam: de vier lipgaten |
| `lc200-rc2_insert-coupon.stl` | 1 | proefblokje met gaten van 3,8 / 4,0 / 4,2 mm, om de juiste maat voor jouw inserts te kiezen |

## Regel
**Ontkoppeling (Vincent 13-12):** het klemdeel zit vast op de hete weerstanden. Het printplatform hangt daar via een
smalle hals aan:
- de warmteweg is ~12× kleiner dan bij een volle plaat;
- de hals buigt in de lengte mee met het uitzettingsverschil;
- samen met soepele aansluitdraden is de print zo goed als mechanisch ontkoppeld.

**De bracket zit nooit in het klempad.** De vier M3-schroeven gaan met de kop direct op de metalen lip, en de
schroefdraad zit getapt in het koellichaam. Kunststof onder schroefdruk kruipt als het warm wordt, en dan is het
thermische contact weg. De beugels lijnen alleen uit en dragen de print. Ze blijven 0,5 mm boven het koellichaam en
de lippen.

## Printen
- **Materiaal:** ASA, of minimaal PETG. Laaghoogte 0,2 mm, 4 wanden, 30 % infill.
- **Beugel:** **staand op de buitenste kopse kant** (de kant met de draadsleuven op het bed). Zo is alles zonder supports
  te printen, en loopt de vernauwing in de laagrichting. De insertgaten liggen dan horizontaal: dat is prima voor
  smeltinserts.
- **Eerst het proefblokje.** Zet een insert in elk gat en kies de maat die strak vastzit zonder te scheuren. Is dat
  niet 4,0 mm, dan pas ik `INSERT_D` aan en genereer ik opnieuw.

## Montagevolgorde (geen verstopte schroeven)
1. **Koellichaam:**
   - boormal op de plek van het paar leggen en vastklemmen;
   - door de vier gaten körnen;
   - boren met Ø 2,5 mm;
   - M3 tappen. Schroefdraadlengte ≥ 6 mm in het aluminium.
2. **Bracket op het paar:**
   - de twee weerstanden naast elkaar, lippen naar buiten;
   - de beugels van bovenaf over beide uiteinden. De soldeerlippen vallen in de sleuven.
3. **Vermogensprint erop:**
   - met 4 nylon M3-afstandhouders male-female;
   - het male-eind gaat door de print in de inserts en klemt de print vast.
4. **Aansluitdraden solderen:** stukje **soepele** 2,5 mm²-litze (~20 mm, kleine bocht) **plat tegen het verticale lipje** solderen (door het gat Ø 1,8 voor de mechanische vastheid). Daarna recht omhoog naar het pad, dat precies boven het gat ligt.
5. **Unit op het koellichaam:**
   - koelpasta onder beide weerstandsvoeten;
   - 4 × M3 door de **toeganggaten in de vermogensprint**, recht op de lippen.
6. **Controller:** op de female-einden van de afstandhouders, en de flatcable insteken.

Om de unit later van het koellichaam te halen: eerst de controller eraf (4 schroeven en de flatcable), dan de vier
lipschroeven.

## Aannames (in de beugel als parameter)

| Parameter | Waarde | Tag |
|---|---|---|
| Paar | 6 + 15 + 15 + 6 = 42 mm, lichaam 15 × 15 × 60, lip 6 × 1,75 | MEASURED |
| Lipgaten | 44,2 × 35,7 mm (mal past) | MEASURED / afgeleid |
| Aansluitdraad | rond Ø 2 mm, ~12,5 mm lang; laatste 5,5 mm plat 0,85 × 3,75, **plat vlak verticaal**, gat Ø 1,8 in het midden (9,75 mm van het lichaam) | MEASURED |
| Draadhoogte | midden van de eindkant, z = 7,5 mm; sleuf 3 mm (Ø 2 + 2 × 0,5), aan de onderkant open | z ASSUME |
| Schroefkop | ≤ Ø 6 mm. Vrije ruimte tot de beugel: 0,9 mm | ASSUME |
| Insertgat | Ø 4,0 × 5,5 mm | ASSUME (proefblokje) |
| Onderkant vermogensprint | 27,7 mm boven het koellichaam (12,7 mm boven de ribben: luchtkanaal voor de ventilator) | PROPOSED |
