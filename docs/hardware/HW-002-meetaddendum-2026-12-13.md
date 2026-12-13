# HW-002 — Meetaddendum 2026-12-13

Bron: fysieke metingen en ontwerpkeuzes door Vincent in overleg met ChatGPT. Dit addendum vervangt geen gevalideerde CAD-tekening.

## MEASURED — door Vincent gerapporteerd
- Aluminium profiel 15 × 15 mm (breedte × hoogte), lengte 60 mm.
- Eén longitudinale lip per weerstand, breedte 6 mm; totale breedte 21 mm.
- Paar naast elkaar, lippen naar buiten; gemeten totale breedte 41,99 mm.
- Lengte inclusief draden 85 mm.
- Twee gaten per lip, Ø 3,5 mm; afstand tussen binnenranden 40,7 mm; buitenrand lip tot gatrand 1,4 mm.

## Afgeleid / VERIFY
- Nominale paarbreedte 42 mm; longitudinale hartafstand 44,2 mm; transversale rand tot hart 3,15 mm; hartafstand rijen 35,7 mm nominaal.
- Voorlopige gatcoördinaten (mm), oorsprong linkeronderhoek, Y langs lengte: (3,15; 7,90), (3,15; 52,10), (38,85; 7,90), (38,85; 52,10).
- Longitudinale symmetrie is ASSUME; fysiek bevestigen. Afgeleide maten nog niet onafhankelijk gemeten. Rekenregressietest nog toe te voegen door Claude.

## REQ / ontwerpintentie Vincent
- PCB mag breder en langer zijn dan het paar; eerdere 45 × 82 mm beperking vervalt. Definitieve contour en PCB-gaten nog open.
- Afzonderlijke klembehuizing drukt beide weerstanden op GoodWe-koellichaam en draagt PCB. PCB zo dicht mogelijk erboven; 1–2 mm vrije ruimte is slechts ASSUME.
- Twee temperatuursensoren onder PCB, door openingen naar weerstandbehuizingen; elektrisch geïsoleerd thermisch contact. Geen klemkracht via PCB of sensoren.
- Afzonderlijke MOSFET-koeling; PCB-uitsparingen kandidaat, niet definitief.
- J101/J102: externe primaire koperrails; Legrand 037389 (990 × 12 × 4 mm, M5) kandidaat. M6 PCB-gat voorlopig behouden als voorstel; banaanbus-schroefdraad, contactweerstand en stroomclassificatie VERIFY.
- Vincent kiest één centrale hoofdzekering, geen individuele modulezekeringen of F101-houder. Beveiligingscoördinatie en afschakelvermogen blijven VERIFY vóór high-current-tests; geen veiligheidsvrijgave.
- J103–J106: 2,5 mm² koper, massief of soepel; Vincent maakt verbindingen zelf, eventueel met gesoldeerde 4 mm banaanstekkers. Afgewerkt gat Ø 2,5 mm en pad Ø 6 mm zijn voorstellen; footprint en trekontlasting verifiëren.

Geen schema, layout, productieorder of architectuuracceptatie gewijzigd. Dit addendum dient als overdracht voor Claude; fysieke verificatie en tests blijven open.
