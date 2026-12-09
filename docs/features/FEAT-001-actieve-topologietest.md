# FEAT-001 — Actieve topologietest: de loadbank controleert zijn eigen bedrading

Status: **Opgenomen in ADR-0010** (verificatie als vrijgavecriterium); dit document beschrijft het idee en de afhankelijkheidsmatrix (discovery-hulpmiddel). Bouwt voort op ADR-0005 (maskers, ononderscheidbare
klassen). Referentiemodel: `topology.py` (`dependency_matrix`, `series_branches`, `open_cell_voltages`).
Tests: `tests/test_topology_discovery.py`.

## Idee
De tien LC200's zijn tien adresseerbare schakelaars, elk met een geïsoleerde U- en I-meting. Daarmee is de bank
zelf een **actieve topologietester**: voordat er 200 A gaat lopen, controleert hij met een stroombegrensde
testspanning of de externe patchbedrading overeenkomt met de ingestelde configuratie. Daar zijn **geen extra
meetkanalen** voor nodig, alleen een testvoeding en software.

## Principe: open-switch voltage detection
In een serietak met alle cellen aan op één na, loopt (bijna) geen stroom. Over de ingeschakelde cellen valt dan
vrijwel geen spanning, dus de **open cel ziet de volledige bronspanning**. Door de open toestand softwarematig
langs alle cellen te laten lopen, ontstaat een **afhankelijkheidsmatrix**:

> D[k][j] = als cel k opengaat (de rest aan), verdwijnt de stroom door cel j.

Cellen die elkaars stroom wederzijds wegnemen, vormen samen één serietak.

| Configuratie | R | Signatuur (n masks "alles-behalve-één") |
|---|---|---|
| 1P10S (één tak van 10) | 6 Ω | één groep van 10; elke open cel ziet ≈ V_bron |
| 2 parallelle takken van 5 in serie | 1,5 Ω | twee groepen van 5 |
| 5 in serie van 2 parallel | 1,5 Ω | geen groepen: de parallelle partner neemt de stroom over |
| 10P1S (10 parallel) | 0,06 Ω | geen afhankelijkheden |

**De notatie "5S2P" is dubbelzinnig.** Twee parallelle takken van 5 en vijf seriegroepen van 2 hebben allebei
1,5 Ω, maar zijn elektrisch verschillend opgebouwd. De UI moet de nesting expliciet maken. De topologietest kan
het verschil zien (`test_same_resistance_different_nesting…`).

## Procedure (firmware/controller)
1. Alle modules uit (default-off).
2. Stroombegrensde testspanning aanbieden (RD6006, 5 V / 3 A, ADR-0005). Eerst **"alles uit" met CH11**: is er een draad over de bron? Dan V ≈ 0 en I = I_lim → stop.
3. Open-klemspanningen van alle modules registreren.
4. Gecontroleerde schakelmaskers doorlopen: alles aan, alles-behalve-één (n×), één aan (n×). Dat zijn dezelfde 22 maskers als in ADR-0005, dus het kost geen extra testtijd.
5. Per masker alle lokale U/I plus CH11 registreren (gesynchroniseerd, ADR-0003).
6. Afhankelijkheden reconstrueren (matrix D → serietakken → structuur).
7. De gevonden topologie vergelijken met de ingestelde configuratie (vergelijking met tolerantie, ADR-0005 besluit 1).
8. Vermogensbedrijf pas vrijgeven na succesvolle verificatie. Bij een afwijking blijft de bank uit en toont de UI welke modules afwijken.

## Grenzen en meetvalkuilen
- **Ingangsimpedantie van de spanningsmeting.** Een "open" cel is niet oneindig: de V-sense-deler (ASSUME 100 kΩ, O-11) vormt samen met de andere cellen een deler. Met één open cel per tak is dat verwaarloosbaar. **Met twee of meer open cellen in één tak hangt de spanningsverdeling volledig van de delertoleranties af (zwevende knoop).** Die maskers alleen op stroom interpreteren.
- **Lekstromen** (MOSFET I_DSS, TVS-lek, vochtige print) verschuiven de open-klemspanning. Drempels kalibreren per module, en vergelijken met een tolerantie in plaats van exacte waarden.
- **Stroombegrenzing.** In 10P1S begrenst de testvoeding op 3 A, dus 0,3 A per cel. Dat ligt ruim boven de stroomresolutie (32 mA/LSB), maar de testspanning op de bank is dan maar 0,18 V. Spanningssignaturen zijn daar zwak; stroom is leidend.
- **Volgorde binnen een serietak** is uit de metingen niet af te leiden. Elektrisch is dat irrelevant voor de belastingsfunctie (ADR-0005, klasse 1).
- **Bypass-draad over een cel ≡ cel niet aangesloten** (ADR-0005, klasse 2). Een bypass die pas tijdens bedrijf ontstaat, valt buiten deze test en wordt afgevangen door de centrale beveiliging (ADR-0004).
- **Volledige reconstructie zonder hypothese** (identificatie in plaats van verificatie) is voor n=10 niet bewezen (O-05). De afhankelijkheidsmatrix maakt die stap echter veel kleiner: serietakken volgen direct uit D.

## Vervolg
- Meervoudige patchfouten en tolerantie (±1–2 % R, lek) toevoegen aan het model.
- Een geneste structuur (bijv. S(P(S,S),C)) volledig uit D plus de één-aan-maskers reconstrueren: onderzoek onder O-05.
- Prototype: meten met 2 modules en echte patchkabels.
