# Open punten en aannames

| ID | Onderwerp | Wat is nodig | Blokkeert |
|---|---|---|---|
| O-01 | MOSFET-keuze | kandidaten met datasheet en voorraad: zie `docs/components/research-2026-12-09.md`. **Voorkeur 80 V** (IPT012N08N5, goedkoper dan de 60 V-variant; de TVS clampt bij foutstroom > 42 V). SOA en TVS-pulsanalyse nog te doen | schematic |
| O-02 | INA181A2-datasheet | uitgangsswing, offset, gain error, bandbreedte en slew (latency 2 µs is een aanname), CMRR | schematic, TS-PROT-02 |
| O-03 | Geïsoleerde DC/DC | B1212S/B2412S-klasse (pin-compatibele parts van andere fabrikanten): rimpel, minimale last 9 mA, nullastspanning (niet gespecificeerd), koppelcapaciteit, CMTI; meten aan twee merken | prototype |
| O-04 | Syncmethode | keuze uit A/B/C (ADR-0003), skew meten aan 2 prototypes | firmware |
| O-05 | Topologie-identificatie | reconstructie zonder hypothese voor n=10, meervoudige fouten, vergelijking met tolerantie | firmware (niet V0.1) |
| O-06 | Zekeringen | worstcase 2,98 kA door de cel en 4,87 kA bij een externe bypass (ASSUME). Modulezekering als brandbeveiliging; centrale zekering of contactor ≥ 7,3 kA DC; I²t tegenover de FET-SOA | schematic |
| O-07 | Kosten | offerte JLCPCB/PCBWay voor 2, 10 en 20 stuks (setup, extended-onderdelen, THT voor de DC/DC) | batch |
| O-08 | Mechaniek | weerstanden ontvangen, GoodWe demonteren, maat van het koellichaam en de printafmetingen bepalen (30 × 65 is het doel, ~40 × 70 realistisch) | layout |
| O-09 | Lusinductantie | patchkabels en DUT-kabels meten (aanname 1 µH) | TS-PROT-03/04 |
| O-10 | R_i van de accu | de DUT-accu meten (aanname 5 mΩ); bepaalt de kortsluitstroom en de zekering | O-06 |
| O-11 | V-sense-deler | definitieve impedantie (beïnvloedt de off-state-signatuur in ADR-0005 en het lekverlies) | schematic |
| O-12 | Fijn V_DS-pad | **besloten: optioneel, footprint DNP** (ADR-0007 §8); de schakeling uitwerken als de footprint vastligt | — |
| O-13 | AUX 12 of 24 V | componentonderzoek: verschil ≤ $0,17 per module, dus volgens het criterium 24 V. Risico: alleen YLPTEC ruim leverbaar bij 24 V. Zelfde SIP-4-pinning, dus een BOM-optie. **Besluit van de gebruiker** | schematic |
| O-14 | Licentie | **besloten**: CERN-OHL-W-2.0 / MIT / CC BY 4.0 (`LICENSING.md`) | — |
| O-15 | Daisy-connector | type, pinrating, kabeldoorsnede (IDC 28 AWG ~2,5 × de weerstand van 24 AWG) | schematic |
| O-16 | Kunststof frame | materiaal en afstand tot een weerstand van 100 W (temperatuur van de behuizing meten) | mechaniek |
| O-17 | CDR-001 | **gesloten**: rev. 0.1 (gereconstrueerd) staat in `docs/reviews/CDR-001.md` | — |
| O-18 | Licentieteksten | `LICENSES/` vullen (reuse download) + SPDX-headers | publicatie |
| O-19 | Flashlayout | paginagrootte, schrijfbeveiliging en optiebytes van de gekozen STM32; bootloader weigert gereserveerde pagina's | firmware |
| O-20 | Inductantie van de weerstanden | L, M en Z(f) meten; oriëntatie pas daarna vastleggen (TS-EMC) | mechaniek, TVS |
| O-21 | Banaanbus op de PCB | concreet part ≥ 32 A met geleidende kraag, datasheet; pulskwalificatie (LC200 28 A RMS > 25,6 A gederated) | ADR-0009 |
| O-22 | Shunt | echte 4-polige 0,5 mΩ niet op voorraad; voorkeur Isabellenhütte BVS-M (2-polig, Kelvin-layout volgens fabrikant, 20 ± 50 ppm/K); tolerantie verifiëren | schematic |
| O-23 | INA181 bij 3,3 V | datasheet specificeert bij 5 V; uitgangsswing en settling bij 3,3 V meten, of de INA op 5 V voeden | schematic |
| O-24 | CHASSIS aan PE of zwevend | **besloten 09-12-2026: CHASSIS zwevend met isolatiebewaking** (SFA-001: enkelfoutveilig in alle topologieën) | — |
| O-25 | Donormateriaal oude energiemeter | demonteren en inventariseren: type van de Santon-schakelaar (DC-rating, afschakelvermogen, kortsluitvastheid), latching relais (DC-geschikt? behoudt zijn toestand bij spanningsverlies), shunt, koper, klemmen. Pas daarna de centrale beveiliging begroten | systeem-BOM |
| O-26 | Datasheet van de weerstanden | typenummer van de bestelde 1,2 Ω / 100 W: spanningsvastheid wikkeling↔behuizing (grens voor de acceptatietest), referentiekoellichaam voor 100 W, TCR, interne thermische weerstand | acceptatietest |
| O-27 | GoodWe-massa en geometrie | wegen (de 3,0 kg in het adiabatische voorbeeld is een aanname), vinoppervlak, fanpositie | TS-THERM-05 |
| O-28 | Plaats van de hoofdzekering bij AC en beide polariteiten | DUT+ bij DC; bij AC of wisselende polariteit beide leidingen of tweepolig (REVIEW-002 C2b) | schematic |
| O-29 | Coördinatie modulezekering ↔ hoofdzekering | back-up-bescherming alleen met een geverifieerde combinatie (fabrikantgegevens, REVIEW-002 M4) | schematic |
| O-30 | Isolatorkanaal voor SYNC | CA-IS3742 (2/2) is vol met TX, DE, RX en HB; SYNC vraagt een vijfde kanaal of een andere aanpak (capability, F-14) | schematic |
| O-31 | Bereik en resolutie van CH11 | maximum 10P1S bij 16 V = 267 A (±400 A niet afgeleid); moet ook de 3 A van de topologietest oplossen (TS-VER-07) | CH11-keuze |

## Eerstvolgende stap
Componentselectie (O-01, O-02, O-03, O-06) met gecontroleerde datasheets en LCSC-voorraad. Daarna het
KiCad-project voor één cel, met hiërarchische sheets en de massanetten uit ADR-0002.
