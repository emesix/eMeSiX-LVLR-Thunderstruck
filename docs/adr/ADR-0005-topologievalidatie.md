# ADR-0005 — Topologievalidatie van het patchpanel

Status: **Voorgesteld**, met rekenkundige onderbouwing (`topology.py`, `tests/test_topology.py`).

## Context
De gebruiker corrigeerde de eerste versie: cellen één voor één inschakelen is niet sluitend, en sommige
configuraties zijn mogelijk elektrisch ononderscheidbaar. Er zijn 1024 schakelmaskers beschikbaar.

## Model
- Een configuratie is een **serie-parallelnetwerk** (SP) van een deelverzameling van de cellen over de bron, met een oriëntatie (±) per cel. Niet-aangesloten cellen meten 0/0.
- Een cel die aan staat: 0,609 Ω. Een cel die uit staat: 100 kΩ, gedomineerd door de V-sense-delers (ASSUME). Een ideaal open schakelaar maakt de spanningsdeling in serie onbepaald.
- Bron: RD6006 in CV/CC, 5 V / 3 A. Elke cel meet (V, I) in haar eigen oriëntatie; CH11 meet (V, I) van de bron.
- Twee configuraties zijn ononderscheidbaar als **elk** masker dezelfde gekwantiseerde meetvector geeft (10 mV / 50 mA).

## Resultaten
| Analyse | Resultaat |
|---|---|
| SP-telling n = 1…5 | 1, 2, 8, 52, 472 (OEIS A006351, gecontroleerd) |
| n = 3, 4 uitputtend (alle deelverzamelingen, structuren en oriëntaties; 95 / 1145 configuraties), alle 2ⁿ maskers | **0** ononderscheidbare klassen |
| Idem met alleen de 2n+2 gestructureerde maskers | **0** |
| Idem, pessimistisch: **alleen stroommeting** (V genegeerd) | **0** |
| n = 5 structuren (838), gestructureerde maskers, V+I en alleen I | **0** |
| n = 10: 200 willekeurige configuraties × alle enkelvoudige patchfouten (cel omgedraaid, twee cellen verwisseld, cel niet aangesloten), 22 maskers | **alle fouten gedetecteerd** |

**Echt ononderscheidbaar** (en daarom gedocumenteerd, niet "opgelost"):
1. **Serievolgorde** van cellen of subnetwerken. Die is elektrisch identiek en dus irrelevant.
2. **Bypass-draad over een cel of subnetwerk ≡ die cellen niet aangesloten.** De overbrugde cellen meten 0/0, en dat is ook wat een niet-aangesloten cel meet. Gevolg: een overbrugde cel is niet als zodanig te herkennen. Daarom moet het verwachte patchschema door de gebruiker worden opgegeven en geverifieerd (zie Besluit 1).
3. Een draad over de **hele bron** is wel zichtbaar: CH11 meet V ≈ 0 en I = I_lim (`test_wire_across_the_source…`).

Een kanttekening: in het delermodel geeft zelfs het masker "alles uit" al structuurinformatie (spanningsdeling
over 100 kΩ-delers). Dat is fysisch correct, maar afhankelijk van de delertolerantie. Daarom is de
pessimistische variant met alleen stroommeting doorgerekend. Die volstaat ook.

## Besluit
1. **Verificatie, geen blinde identificatie.** De gebruiker kiest of tekent de bedoelde patchconfiguratie in de UI. De firmware voorspelt de meetvectoren voor de 22 gestructureerde maskers en vergelijkt die met een tolerantie (niet met exacte kwantisatie). Bij een afwijking wordt het armen geweigerd ("TOEDELOEDOEKIE !!!").
2. **Standaardset: 22 maskers** (alles uit, alles aan, 10 × één cel aan, 10 × alles-behalve-één). **Uitgebreide test:** alle 1024 maskers, als het model van een cel niet past.
3. Volgorde: eerst "alles uit" met CH11 (kortsluiting of verkeerde bron?), daarna de rest. Overschrijdt een masker de 3 A of de voorspelling, dan stopt de test direct.
4. Identificatie (de structuur reconstrueren zonder hypothese) is wiskundig mogelijk gebleken tot n=5, maar voor n=10 niet uitputtend bewezen. Het staat als onderzoekspunt in O-05.

## Grenzen van het bewijs
Ideale, identieke cellen, een lineair model en kwantisatie zonder ruis. Echte tolerantie (±1–2 % in R) helpt bij het
onderscheiden, maar vraagt een vergelijking met tolerantie. Bij n=10 is het een steekproef (200 configuraties ×
alle enkelvoudige fouten), geen uitputtend bewijs. Meervoudige fouten zijn niet onderzocht.
