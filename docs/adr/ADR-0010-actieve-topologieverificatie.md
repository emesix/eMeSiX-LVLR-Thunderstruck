# ADR-0010 — Active Topology Verification

Status: **Aanvaard** (gebruikersbesluit 09-12-2026), modelmatig onderbouwd; hardware VERIFY.
Bouwt voort op ADR-0005 en FEAT-001. Referentiemodellen: `topology.py` (`strings_config`, `dependency_matrix`,
`balance_violations`), `verification.py`. Tests: `test_verification.py`, `test_topology_discovery.py`, `test_balance.py`.

## Verificatie ≠ discovery
| | Topology **verification** | Topology **discovery** |
|---|---|---|
| Invoer | ingestelde configuratie + metingen | alleen metingen |
| Vraag | klopt de bedrading met wat de gebruiker heeft ingesteld? | welke bedrading is dit? |
| Status | **dit ADR, vrijgavecriterium** | alleen hulpmiddel (afhankelijkheidsmatrix, FEAT-001); **volledige reconstructie wordt niet geclaimd** (O-05) |

## Notatie
**nPmS = n parallelle strings van elk m cellen in serie.** Ondersteund: **1P10S** (6 Ω), **2P5S** (1,5 Ω),
**5P2S** (0,24 Ω), **10P1S** (0,06 Ω). De oudere notatie "5S2P" uit ADR-0007 is dubbelzinnig en vervalt.

## Procedure
Stroombegrensde testbron (RD6006, 5 V / 3 A). Maskers: all-off, all-on, single-on (n×), single-open (n×) = 22.
Bij single-open: de **open-klemspanning** over de uitgeschakelde module en de **stroomverandering** in alle andere
modules. Vergelijking met de nominale voorspelling voor de ingestelde configuratie, met een tolerantievenster.
**Vermogensbedrijf wordt pas vrijgegeven na een geslaagde verificatie** (TS-VER-05).

## Model van de niet-idealiteiten (`verification.Hardware`, alles ASSUME/VERIFY)
| Effect | Model | Waarde |
|---|---|---|
| Spreiding R_on | uniform | ±2 % |
| Ingangsimpedantie U-meting | deler | 100 kΩ ± 1 % (O-11) |
| MOSFET-lek I_DSS | parallel aan de deler, uniform 0…max | 100 µA (getest tot 1 mA) |
| Zwevende knooppunten | U van een open cel **alleen geëvalueerd bij single-open** | beleid |
| Meetonzekerheid | gauss | σ_U 10 mV, σ_I 40 mA |
| Patchfouten | omgedraaid, ontbrekend, overbrugd, verkeerde string, ongewenste brug tussen strings | `string_patch_faults` |

## Resultaten (Monte Carlo, model)
| Configuratie | Fouten | Valse afkeur (22 maskers) | Gemist (22 maskers) | Gemist met alleen all-on |
|---|---|---|---|---|
| 1P10S | 30 | 0 / 10 builds | 0 | 0 |
| 2P5S | 36 | 0 | 0 | **alle 4 bruggen** |
| 5P2S | 36 | 0 | 0 | **brug** |
| 10P1S | 40 | 0 | 0 | **alle 10 "verkeerde string"** |

- **Een brug tussen gelijke strings is onzichtbaar met all-on.** De middenpunten liggen op gelijke potentiaal, dus er loopt geen stroom door de brug. Pas als er een cel opengaat, gaat er stroom door de brug lopen. Single-open is daarom **noodzakelijk**, niet optioneel.
- **Het tolerantievenster moet de meetruis volgen.** Bij σ_I = 80 mA wijst een venster van 0,2 A goede bedrading af (9/10). Een venster van 0,4 A herstelt dat. De detectie bleef in het model intact tot een stroomvenster van 1 A, omdat de open-klemspanning (≈ V_bron tegenover ≈ 0) een grote marge geeft.
- **Niet onderscheidbaar** (als fout gedetecteerd, maar onderling niet te onderscheiden): bypass ≡ ontbrekende cel. Volgorde binnen een string is elektrisch irrelevant (ADR-0005).

## Grenzen van het bewijs
Dit is modelbewijs: lineaire cellen, enkelvoudige fouten, 10 builds per configuratie, alleen de vier
standaardconfiguraties. Niet onderzocht: meervoudige fouten, niet-lineaire lekstromen, thermische drift
tijdens de test, contactweerstand van de patchkabels. **Hardwarebewijs ontbreekt** totdat er gemeten is op 2
prototypes met echte patchkabels (TS-VER-06).
