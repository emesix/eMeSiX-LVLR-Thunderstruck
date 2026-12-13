# LC200 rev. A RC1 — mechanische proefpas (V-1)

Gegenereerd door `hardware/lc200/kicad/tools/mech_rev_a.py` uit de gecommitte `lc200.kicad_pcb`. De generator is
bit-voor-bit reproduceerbaar. Dit is een **mechanische proefpas**: geen elektrische of thermische vrijgave, geen
klembehuizing. Alle STL-bestanden zijn in **mm, schaal 1:1**. Assen: x naar rechts, y omhoog vanaf de linkeronderhoek van
de print (oorsprong van de boorbestanden), z omhoog vanaf de onderzijde van de print.

| Bestand | Wat | Printen |
|---|---|---|
| `lc200-rev-a-rc1_pcb-dummy.stl` | print 50 × 107 × 1,6 mm met **alle** gaten van de footprints (M3 Ø 3,2, M6 Ø 6,4, draadpads Ø 2,5, header- en NTC-gaten), gegraveerde labels, barrièreband en de **voorgestelde positie van het weerstandspaar** (lichaam, lippen, lipgaten, draden) | ja, bovenzijde boven, zonder supports |
| `lc200-rev-a-rc1_pair-template.stl` | mal 42 × 85 × 2 mm: voetafdruk van het paar met de vier lipgaten Ø 3,5 op de **afgeleide, voorlopige** posities, de lippen, de draaduitgangen en een NTC-kruis midden op elk profiel | ja, zonder supports |
| `lc200-rev-a-rc1_envelope.stl` | print met KiCad-3D-modellen van alle bestukte parts, plus keep-outvolumes: M6-bout/moer, draadpads, NTC-kolommen, CA-33-gap-padvlak, pinnen van PS401 | voor CAD/visueel; printen alleen met supports, **niet voor de pasmeting** |
| `*.scad` | OpenSCAD-bron van elk model (gegenereerd; wijzig de generator, niet deze bestanden) | — |

## Printinstructie (Bambu Studio)
- **Geen schaalcorrectie.** Weiger de vraag om inches te converteren.
- Gebruik PLA of PETG, laaghoogte 0,2 mm, 3 wanden en 15 % infill. Leg het model plat met de gravure boven.
- Laat X-Y-gatcompensatie op 0. FDM-gaten vallen meestal 0,1–0,3 mm te klein uit. **Boor ze op** (3,2 / 3,5 / 6,4 mm)
  in plaats van te schalen: de **posities** zijn wat telt, niet de diameter.

## Maatcontrole na het printen (schuifmaat)
| Model | Maat | Nominaal |
|---|---|---|
| dummy | buitenmaat | 50,0 × 107,0 mm, dikte 1,6 mm |
| dummy | H1–H2 (boven), buitenkant tot buitenkant gaten | 48,0 mm (hart 44,8) |
| dummy | H1–H3 (links), buitenkant tot buitenkant gaten | 60,7 mm (hart 57,5) |
| mal | buitenmaat | 42,0 × 85,0 mm |
| mal | lipgaten in de lengte, binnenrand tot binnenrand | **40,7 mm** = jouw meting op het paar |
| mal | lipgaten dwars, binnenrand tot binnenrand | 32,2 mm (hart 35,7) |

Wijkt een buitenmaat meer dan 0,3 mm af, dan is de printer niet goed gekalibreerd. Corrigeer in dat geval de printer en niet het model.

## Proefpas
1. **Mal onder het echte paar.** Leg de mal op tafel en het paar erop, lippen naar buiten, RES_HI-einde aan de kant van de
   gravure "RES_HI". Steek vier M3-bouten of Ø 3,5-pennen door de lipgaten in de mal.
   - Alle vier gaan erin zonder kracht: het gatpatroon en de symmetrie in de lengte zijn bevestigd.
   - Gaan ze er niet in: meet de verschuiving per gat.
   - Kijk ook of de draden echt in het midden van elk profieluiteinde uitkomen, één per einde, ~12,5 mm lang (ASSUME).
2. **Dummy boven het paar**, met 1–2 mm ruimte (bijvoorbeeld op twee stripjes van 1,5 mm op de profielen):
   - Valt de gegraveerde paarcontour samen met het echte paar?
   - Staan NTC1 en NTC2 boven een vlak deel van de profielbovenkant?
   - Vallen H1–H4 naast het paar, zodat de klembehuizing er een bevestigingspunt kan bieden?
   - Zijn J104/J106 te bereiken met de draden aan het RES_LO-einde?
   - **J103/J105 (RES_HI):** verwacht **niet** bereikbaar (zie hieronder).
3. **Melden:** een foto van beide stappen plus de afwijkingen in mm. Daarmee wordt V-1 vrijgegeven of de layout aangepast.

## Verwachte bevinding (analyse 13-12-2026, door de proefpas te bevestigen)
De pads J103/J105 (PWR_A ↔ RES_HI) liggen in de layout op y = 34 / 39,5 mm vanaf de bovenrand. Dat is **boven het
weerstandslichaam** (y 22–82 in de voorgestelde positie), waar onder de print maar 1–2 mm ruimte is. De RES_HI-draden
komen uit bij y 9,5–22, onder het SYS-domein. Ze kunnen J103/J105 dus niet bereiken zonder onder de print over het
profiel te lopen, en ook niet zonder onder het SYS-domein door te gaan. Dat laatste is niet gewenst voor de isolatie.

De test `test_resistor_wire_pads_are_reachable_beside_the_body` staat als strikte xfail en slaat om zodra de layout
klopt. De voorgestelde oplossing staat in HW-007 §8. Die wordt pas uitgevoerd na de proefpas, omdat de proefpas ook de
draaduitgang bevestigt.
