# LC200 KiCad — rev. A

Universele geïsoleerde AC/DC-schakelprint (ADR-0009). Ontwerpbeschrijving, componenten en open punten:
`docs/hardware/HW-002-lc200-rev-a.md`. **Geen productieorder**; eerst twee prototypes.

| Bestand | Inhoud |
|---|---|
| `lc200.kicad_sch` | hoofdblad met zes subbladen: vermogen, meetketen, hardwarebeveiliging, geïsoleerde voeding, communicatie, controller |
| `lc200.kicad_sym`, `lc200.pretty/` | projectsymbolen (pinout uit de datasheets) en eigen footprints (shunt met Kelvin-taps, SIP-4 DC/DC) |
| `lc200.kicad_pcb` | **voorlopige plaatsing**, niet gerouteerd, contour is een plaatshouder tot na de 3D-scan |
| `bom/` | JLCPCB-BOM en volledige BOM met status (DS/LISTING/OPEN) en DNP |
| `tools/` | `lc200_design.py` (bron), `generate.py`, `check_netlist.py` |

Opnieuw genereren en controleren:

```sh
python3 hardware/lc200/kicad/tools/generate.py --pcb          # system-python: pcbnew
kicad-cli sch erc hardware/lc200/kicad/lc200.kicad_sch
uv run pytest tests/test_lc200_rev_a.py                       # netlijstregels + KiCad-netlijst = bron
```

Massanetten volgens ADR-0002; nooit een generiek GND-symbool. Alleen U301 (isolator) en PS401 (DC/DC) raken zowel
SYS_GND als het celdomein (test `test_only_isolator_and_dcdc_cross_the_barrier`).
