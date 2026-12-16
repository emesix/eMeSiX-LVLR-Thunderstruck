# LC200 RC2 — printbare proefmodellen 1:1 (gegenereerd)

Opnieuw maken: `python3 hardware/lc200/kicad/tools/stl_rc2.py`. Revisie en hashes staan in `../MANIFEST.json`.
Dit zijn modellen voor een **fysieke proefpassing**. Het zijn geen fabricagedata en geen mechanische vrijgave.

## Onderdelen per module

| Bestand | Aantal | Wat | Status |
|---|---|---|---|
| `print_power-board.stl` | 1 | omtrek en gaten uit de `.kicad_pcb`, 1,6 mm dik, enveloppen van onderdelen ≥ 1,5 mm hoog | uit de plaatsing |
| `print_controller-board.stl` | 1 | idem, met kraaggaten Ø 13, randuitsparing L en keepout-ringen (0,4 mm ingegraveerd: A r 10,5, B/L r 7,0) | uit de plaatsing |
| `print_towers-3x_VOORLOPIG.stl` | 3 torens | zeskant 10 SW × 10 mm (HW-014, was 20), gat 6,4 | **VOORLOPIG** |
| `print_standoffs-4x_ASSUME.stl` | 4 | M3-afstandhouder 5,5 SW × 10, gat 3,2. Een gekochte M3 × 10 is beter | ASSUME |
| `print_fin-envelope_VOORLOPIG.stl` | 1 | ruimte voor koelribben onder Q101/Q102, 20,4 × 13,8 × 9,3 (HW-014 §4); onder de vermogensprint houden | **VOORLOPIG** |
| `print_banana-bridge-set_VOORLOPIG.stl` | 1 set | 3 buskragen Ø 12 × 6,6; brug op 19,05 met pinnen Ø 4; losse stapelstift Ø 8 × 22 | **VOORLOPIG** (O-21) |
| `print_b2b-bodies_VOORLOPIG.stl` | 1 set | TSW-lichamen 2×7/2×6 (2,54 hoog) en BCS-lichamen (7,37 hoog), gaten 1,1 | **VOORLOPIG** (HW-012) |
| `print_lid_VOORLOPIG.stl` | 1 | deksel/patchpaneel 56 × 88,5 × 2 | **VOORLOPIG** |

**Snelle maatcheck in één stuk:** `print_mockup-board-stack.stl` bevat beide printplaten met enveloppen, op de vier M3-afstandhouders (H1–H4), 50 × 82,5 × 25,2 mm (tussenruimte 10 mm, HW-014).
- **Niet in de stapel:** de doorverbindingen tussen de printen. Dat zijn de drie torens (A, B, L), de B2B-headers en -sockets en de banaanset. Die zitten in de losse bestanden hierboven.
- **Zo printen:** de vermogensprint ligt plat op het bed. De controller overspant de spleet van 10 mm, dus zet (tree-)support aan, alleen onder de controller.
- **Gebruik:** samen met het frame, bijvoorbeeld 3×, om omtrek, hoogte, gaten en afstanden te controleren.

Ook nodig:
- het frame: `../../lc200-rc2-bracket/lc200-rc2_frame.stl` (goedgekeurde klem, ongewijzigd behalve de kom onder L);
- de mal: `../lc200-rc2_placement-jig_left.stl` en `_right.stl`.

## Printen (snel en zuinig, maten blijven exact)
- **Alles ligt plat op het bed en print zonder support.** De brug ligt op zijn bovenkant met de pinnen omhoog.
- **Voorstel:**
  - PLA of PETG;
  - laag 0,2 mm (0,12 mm voor de printplaten, dan klopt 1,6 mm beter);
  - 2 perimeters, 10–15 % infill.
- **Maatkritisch, daarna nameten:**
  - dikte van de printplaten (1,6);
  - lengte van torens en afstandhouders (20,0);
  - gaten M3 (3,2) en M6 (6,4);
  - kraaggat (13);
  - steek van de brug (19,05).

  Geprinte gaten vallen meestal 0,1–0,3 mm te klein uit: **naboren tot de nominale maat**. Het model is nominaal
  gelaten, zodat de montagegeometrie niet verschuift.
- **Niet in de printmodellen:** onderdelen lager dan 1,5 mm (die doen er voor de passing niet toe) en de pinstaarten
  aan de onderkant. In de assemblage-STL staan ze wel, met de echte KiCad-modellen.
- **Montage proefmodel:**
  1. Torens met M6-draadeind of een M6-bout van onder door de vermogensprint.
  2. TSW-lichaam op de vermogensprint.
  3. Pinnen van 0,64 mm draad, of een echte TSW.
  4. Afstandhouders op H1–H4.
  5. Controller erop.
  6. Kragen door de kraaggaten op de torens.
  7. Brug op A–B.

## Wat je ermee controleert (HW-013 §11)
- montagevolgorde en bereikbaarheid;
- afstand tussen de tien modules;
- ruimte voor busbars en bedrading;
- LOAD/BYPASS (brug op A–B);
- ruimte voor extra koeling van de FET's;
- luchtstroom en bouwhoogte;
- één module vervangen zonder de buren los te nemen.
