# LC200 RC2 — STL-set 1:1 (gegenereerd)

Niet met de hand bewerken. Opnieuw maken met:

    python3 hardware/lc200/kicad/tools/stl_rc2.py

Inhoud, assenstelsel en status per bestand: [HW-013 §10 en §11](../../../../docs/hardware/HW-013-lc200-load-bypass.md).
Stackhoogte (tussenruimte 10 mm), koelreservering en luchtramen in de klem: [HW-014](../../../../docs/hardware/HW-014-lc200-rc2-stackhoogte-koelreservering.md).

- **`print/`:** losse delen voor de fysieke proefpassing, met printadvies ([print/README.md](print/README.md)).
- **`MANIFEST.json`:** revisie (broncommit, toolversies, sha256 van bronnen en uitvoer). `test_stl_rc2.py` controleert
  dat de set bij de huidige bronnen hoort.

- **`*_VOORLOPIG.stl`:** onderdelen die nog niet gekozen zijn (bus, brug, toren, Samtec, deksel). De maten zijn ASSUME.
- **`*_REFERENCE.stl`:** weerstandspaar uit de gemeten maten.

De printen komen uit de plaatsing, nog niet gerouteerd (`PLACEMENT_ONLY`). Niet geschikt als fabricagedata.
