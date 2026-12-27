# Open punten en aannames

## AUDIT-002 · open verificatiepunten (18-12-2026)

Nummering van ChatGPT (AUDIT-002, bundel `72b1041`) overgenomen; bestaande O-nummers blijven. Status na `claude/main-controller`.

| ID | Onderwerp | Wat er nu ligt | Wat nog ontbreekt |
|---|---|---|---|
| A2-01 | Stopgeheugen | flipflop na de AND + TIM1-break (CA-74, HW-020 §5.9) | proef: korte stop, dender, UVLO, vastgelopen MCU met lopende timer, oud GATE_CMD |
| A2-02 | AUX-voeding | TVS + schakelaar per arm; fout vasthouden | **niet blokkerend (Vincent 18-12):** de 24 V-bron is nog niet gekozen (de huidige acculader is ongeschikt); kabels ~30 cm. Controle op het prototype |
| A2-03 | Restenergie en gedeelde warmte | SFMEA bevinding 10/11, CA-76 | pulsrating gemonteerd paar; C/ESR HiCap; besluit Vincent (O-33, D-01) |
| A2-04 | Binding opdracht ↔ meting, identiteit | CA-77 | firmware-protocol: bevestigd masker, UID, arm, adres en event per record; koppeling meetprint ↔ kalibratie |
| A2-05 | Schaal en geldigheid | CA-78 | schaalpunt bij de echte grens, oversturing, onzekerheidsregel |
| A2-06 | Scheider- en IMD-toestanden | CA-79 | eigen IMD-schema enkelpolige start (minbrug); begrensde toetsfase voor `contact_state` (0,821 A in 1P10S bij 5 V/3 A) |
| A2-07 | Tripmodel LC200 (INA181 0,99108, R530/R206) | open, geen RC2-wijziging | O-39: uitschakelpiek 244 A bij 3,7 µs (koude HiCap) tegenover TVS-klempunt 35,7 A |
| A2-08 | Fase lokale filters | 33,13° bij 10 kHz alleen al passief: lokale celmetingen niet voor fase | V1/S1 centraal ijken (TS-CH11-12) |
| A2-09 | Pinmatrix en protocolbudget | USART-indeling §2.1; TIM1 PA8/9/10 + PC13 | volledige pinmatrix; 5 × 24 B bij 1 Mbit/s = 1,20 ms tegen ~1,9 ms timeout |
| A2-10 | Mechaniek, BOM, DFM | — | O-53/54/21, sensoropening, gecombineerde BOM tegen functie |
| A2-11 | Oude eisen tegen actuele varianten | — | één actueel voorstel (TS-PROT-05/11, TS-AUX-03, TS-RCM-01, TS-ISW-01, TS-SAFE-11) |
| A2-12 | Bewijsbeheer | CA-73 | — |

## Synchronisatie 16-12-2026: afsluiting LC200 RC2
De ontwikkelfase LC200 RC2 is afgesloten en bevroren (`HANDOVER.md`). Hieronder staat de stand van de punten die door
RC2 zijn veranderd. De tabel verderop blijft de historie. Punten voor de hoofdcontroller staan in
`HANDOVER-MAIN-CONTROLLER.md` §5 (HC-1…HC-11).

| ID | Stand 16-12-2026 |
|---|---|
| O-03 | RC2 houdt B2412S-1WR3 (PS401). Rimpel, minimale last en nullast meten op de kwalificatiesets |
| O-04 | Besloten: A + C, geen SYNC-ader (ADR-0003). De skew meten op 2 prototypes (HC-4) |
| O-07 | Kostenmodel `bom_rc2.order_cost` + `hand_parts_cost`: ≈ $530–615 voor 15 sets. **Open tot de JLCPCB-offerte** (I-4) |
| O-08, O-34, O-37 | Printcontour 50 × 82,5 mm vastgesteld na de proefpassing (HW-014). Het vlak van het koellichaam meten of scannen voor de definitieve indeling van 10 cartridges blijft open (freeze #11) |
| O-15 | Vervangen door de SATA-systeemkabel (HW-010 §2a). Printconnector J303 = Hanbo C56202643. Pinrating VERIFY; **P1-oriëntatie aan een exemplaar = orderstop (O-53)** |
| O-21 | Banaanbus, toren en brug nog niet gekozen: inkoop vóór de bestelling (I-3), pulskwalificatie C-7 |
| O-35 | CA-33-vensters en koelribreservering (HW-014) in RC2. IR-meting op de kwalificatiesets (C-1) |
| O-38, O-42 | Zend-duty van de modules wordt een eis aan het protocol (HC-2) |
| O-39 | Ongewijzigd open; kwalificatie C-5; strikte xfail blijft |
| O-40 | **D-01…D-15 bewust open voor de nieuwe ontwikkelfase** (Vincent 16-12) |
| O-48 | Besloten: vermogensprint 2 oz buiten / 1 oz binnen, controller 1 oz (HW-016). JLCPCB-DFM bij de offerte (O-54) |
| O-49 | `tools/check_all.sh` draait lokaal (incl. DRC/pariteit RC2); CI-runner nog open |
| O-53 | **Nieuw, orderstop:** SATA-pinout (P1 aan de sleutelkant) bevestigen aan een echt exemplaar van C56202643 (HW-016 §9) |
| O-54 | **Nieuw, vóór de bestelling:** DFM-beoordeling van de Gerbers door JLCPCB (0,15 / 0,15 mm op de 2 oz-buitenlagen; HW-016 F-3, I-4) |
| O-55 | **Gesloten (Vincent 16-12, HC-1):** individuele modulebesturing via RS-485; bij communicatieverlies de actieve test afbreken en beide gedeelde heartbeatlijnen stoppen (TS-PROT-11 herzien) |

Geplande besteldatum LC200 RC2: **16-01-2027**. Niet bestellen zonder Vincents expliciete opdracht.

## Hoofdcontroller: open punten uit de review van PR #4 (16-12-2026)
Architectuur: HW-017, faalwijzen: SFMEA-001. Correcties in het register CA-51…CA-56.

| ID | Onderwerp | Wat is nodig | Blokkeert |
|---|---|---|---|
| O-56 | Laag stroombereik CH11 via de RD6006-uitlezing (N-2 optie 3) | meting tegen een onafhankelijke referentie: nulpunt, punten tot 3 A, σ, offset, herhaalbaarheid, insteltijd, CV/CC, uitlezing per masker, linkuitval | CH11-schema (DNP-terugval optie 2) |
| O-57 | IMD-dekking | wat de brug ziet met de scheider open/dicht; zwevende segmenten achter open cellen via de V-sense-delers kwantificeren (HW-017 §5.1, S-15) | CH11-schema |
| O-58 | Heartbeat: foutisolatie en herstel | HW-010 §7 op beide armen met verkeer; laatste flank, opstart, afvaltijd; herstelproef met hoog gehouden `GATE_CMD` (S-5, S-6, S-26) | kwalificatie, firmware |
| O-59 | Gedeeld domein CH11 + IMD | referentieverschuiving met geldige frames, stilstaande data, open Kelvin-draad apart beproeven (S-13, D-10) | kwalificatie |
| O-60 | Aansluiting RD6006 en onbedoelde retouren | aansluitwijze tijdens de topologietest; retour via USB/netaarde van de RD6006, scoopaarde (HW-017 §5.1). Voorstel: RD6006 en MCB elk apart via USB op de pc, USART5 gereserveerd (HW-020 §2.2) | CH11-schema |
| O-61 | Detectie van paden buiten de FET's (S-28) en via een bodydiode (S-27) | CH11-vergelijking bij elk commando (TS-MCB-10): drempel en reactietijd vastleggen in de firmware | TS-MCB-10 |
| O-62 | LEM voor de verschilstroom | type (donor of nieuw), doorvoer voor beide busbars, voeding en uitgang, gevoeligheid voor de positie van de geleiders bij ~280 A; waarschuwings- en afschakelgrens | MCB-schema, mechaniek |
| O-63 | Hoofdstroom S1: shunt of LEM, blindstroom in AC | frequentiebereik; shunt-L en LEM-fase van kandidaten; simultane U/I-sampling; fasekalibratie op de ohmse bank (HW-018 §2) | CH11-/MCB-schema |
| O-64 | 3D-geprinte mal door de LEM | maat tegen de opening (koppelt busbar- en LEM-keuze), isolatie bar ↔ bar ontworpen tot 60 V, materiaal tegen busbartemperatuur, herhaalbaar centreren (HW-018 §4) | mechaniek |
| O-65 | Meetband | voorstel 10 kHz gekalibreerd, 100 kHz ontwerpdoel snelle analoge paden; fasezuiverheid en anti-aliasfilter meten (HW-018 §2) | meet-piggyback |
| O-66 | Scope-piggyback en BNC-massa | kanalen, schaal, bandbreedte; geïsoleerde paneelmontage van alle BNC's (ook trigger); IMD-proef met en zonder scope/USB en een bekende lekweerstand naar de mantel; invloed op de primaire kanalen (HW-019 §3) | scope-piggyback |
| O-67 | RS-485-topologie met arm C | segment per arm (advies) / doorlussen / korte stub; twee afsluitingen per segment; proef met verkeer op de echte kabel (HW-019 §5) | MCB-schema |

## Register (historie, stand tot 13-12-2026)

| ID | Onderwerp | Wat is nodig | Blokkeert |
|---|---|---|---|
| O-01 | MOSFET-keuze | kandidaten met datasheet en voorraad: zie `docs/components/research-2026-12-09.md`. **Voorkeur 80 V** (IPT012N08N5, goedkoper dan de 60 V-variant; de TVS clampt bij foutstroom > 42 V). **Gekozen in rev. A (C531199, HW-002).** SOA en TVS-pulsanalyse nog te doen | layout, proto |
| O-02 | INA181A2-datasheet | pinout gecontroleerd, in rev. A (C2058784). Nog: uitgangsswing, offset, gain error, bandbreedte en slew (latency 2 µs is een aanname), CMRR | schematic, TS-PROT-02 |
| O-03 | Geïsoleerde DC/DC | B1212S/B2412S-klasse (pin-compatibele parts van andere fabrikanten): rimpel, minimale last 9 mA, nullastspanning (niet gespecificeerd), koppelcapaciteit, CMTI; meten aan twee merken. Rev. A: YLPTEC B2412S-1WR3 (C5369469), minimale last 2 × 2,7 kΩ = 8,9 mA bij 12 V; bij de laagste rail (10,1 V) 7,5 mA, de LDO vult aan (meten) | prototype |
| O-04 | Syncmethode | keuze uit A/B/C (ADR-0003), skew meten aan 2 prototypes | firmware |
| O-05 | Topologie-identificatie | reconstructie zonder hypothese voor n=10, meervoudige fouten, vergelijking met tolerantie | firmware (niet V0.1) |
| O-06 | Zekeringen | worstcase door de cel 2,98 kA (accu) / 3,64 kA (HiCap), externe bypass 4,87 kA (accu) / 6,4 kA (HiCap, ESR 2 mΩ ASSUME). *(13-12: geen modulezekering meer, alleen een centrale hoofdzekering, ADR-0004 #4.)* Modulezekering als brandbeveiliging; centrale zekering ≥ 9,6 kA DC tot de ESR gemeten is (≥ 2,8 mΩ → 7,3 kA; HDA-05, O-32); I²t tegenover de FET-SOA | schematic |
| O-07 | Kosten | offerte JLCPCB/PCBWay voor 2, 10 en 20 stuks (setup, extended-onderdelen, THT voor de DC/DC) | batch |
| O-08 | Mechaniek | GoodWe **gedemonteerd** (HW-001); weerstanden ontvangen en meten, printafmetingen bepalen. **Rev. A-plaatsing: 45 × 92 mm dubbelzijdig nodig, ~10 mm langer dan een paar** (HW-002 §6); bus-, zekering- en headerkeuze zijn de hefbomen. Contour na 3D-scan | layout |
| O-09 | Lusinductantie | patchkabels en DUT-kabels meten (aanname 1 µH) | TS-PROT-03/04 |
| O-10 | R_i van de accu | de DUT-accu meten (aanname 5 mΩ); bepaalt de kortsluitstroom en de zekering | O-06 |
| O-11 | V-sense-deler | **rev. A: 1 MΩ/51 kΩ naar VREF, enkelzijdig per knooppunt** (HW-002). Topologieverificatie blijft sluitend met ~2,1 MΩ over een open cel (`test_rev_a_divider_impedance…`); delertolerantie en lek op het prototype meten | proto |
| O-12 | Fijn V_DS-pad | **besloten: optioneel, footprint DNP** (ADR-0007 §8); de schakeling uitwerken als de footprint vastligt | — |
| O-13 | AUX 12 of 24 V | **besloten door de gebruiker: 24 V** (B2412S-klasse). 12 V blijft een alternatieve BOM-configuratie op dezelfde PCB (zelfde SIP-4-pinning). Risico: bij 24 V alleen YLPTEC ruim leverbaar | — |
| O-14 | Licentie | **besloten**: CERN-OHL-W-2.0 / MIT / CC BY 4.0 (`LICENSING.md`) | — |
| O-15 | Daisy-connector | rev. A: BH254V-10P (2 × 5 IDC, 3 A per pin volgens catalogus), pinout voorstel in HW-002 §4.5. Nog: pinrating uit een echte datasheet, kabeldoorsnede (IDC 28 AWG ~2,5 × de weerstand van 24 AWG) | proto |
| O-16 | Kunststof frame | materiaal en afstand tot een weerstand van 100 W (temperatuur van de behuizing meten) | mechaniek |
| O-17 | CDR-001 | **gesloten**: rev. 0.1 (gereconstrueerd) staat in `docs/reviews/CDR-001.md` | — |
| O-18 | Licentieteksten | `LICENSES/` gevuld (12-12-2026); SPDX-headers per bestand nog aanbrengen | — |
| O-19 | Flashlayout | paginagrootte, schrijfbeveiliging en optiebytes van de gekozen STM32; bootloader weigert gereserveerde pagina's | firmware |
| O-20 | Inductantie van de weerstanden | L, M en Z(f) meten; oriëntatie pas daarna vastleggen (TS-EMC) | mechaniek, TVS |
| O-21 | Banaanbus op de PCB | rev. A heeft een M6-gat Ø 6,4 (Vincent 13-12: aansluiting via korte flexibele verbinding vanaf de Legrand-rail 12 × 4 mm met M5; de 4 mm-bussen worden apart gekarakteriseerd, open bussen niet voor 230 V). Concreet part ≥ 32 A met geleidende kraag, datasheet; pulskwalificatie (LC200 28 A RMS > 25,6 A gederated) | ADR-0009 |
| O-22 | Shunt | echte 4-polige 0,5 mΩ niet op voorraad; voorkeur Isabellenhütte BVS-M (2-polig, Kelvin-layout volgens fabrikant, 20 ± 50 ppm/K); **gekozen in rev. A** (C466580, footprint met Kelvin-taps volgens de datasheet); tolerantie verifiëren | proto |
| O-23 | INA181 bij 3,3 V | **gecorrigeerd (HDA2-08, CA-39):** 3,3 V valt binnen het gespecificeerde voedingsbereik 2,7–5,5 V (SBOS793H); de karakterisatietabel is bij 5 V. Open is alleen de prestatie: uitgangsswing, settling en offset in de 3,3 V/VREF-configuratie op het prototype bevestigen | proto |
| O-24 | CHASSIS aan PE of zwevend | **besloten 09-12-2026: CHASSIS zwevend met isolatiebewaking** (SFA-001: enkelfoutveilig in alle topologieën) | — |
| O-25 | Donormateriaal oude energiemeter en GoodWe | GoodWe-lastscheider **GHX5-32P**: I_e 25 A, I_th 32 A, DC-21B → niet als hoofdscheider bij 263 A (HW-001 §6). **Vraag aan de gebruiker:** moet de scheider na HDA-04 nog onder last schakelen (TS-SAFE-06), of volstaat stroomloos bedienen met voldoende I_cw? Energiemeter nog inventariseren: Santon-schakelaar (DC-rating, afschakelvermogen, kortsluitvastheid), latching relais (DC-geschikt? behoudt zijn toestand bij spanningsverlies), shunt, koper, klemmen. Pas daarna de centrale beveiliging begroten | systeem-BOM |
| O-26 | Datasheet van de weerstanden | typenummer van de bestelde 1,2 Ω / 100 W: spanningsvastheid wikkeling↔behuizing (grens voor de acceptatietest), referentiekoellichaam voor 100 W, TCR, interne thermische weerstand | acceptatietest |
| O-27 | GoodWe-geometrie | massa **gewogen: 2,2 kg** (was 3,0 kg aangenomen). Nog: dikte basisplaat (HW-04), vinoppervlak, fanpositie, legering | TS-THERM-05 |
| O-28 | Plaats van de hoofdzekering bij AC en beide polariteiten | DUT+ bij DC; bij AC of wisselende polariteit beide leidingen of tweepolig (REVIEW-002 C2b) | schematic |
| O-29 | Coördinatie modulezekering ↔ hoofdzekering *(13-12: alleen de hoofdzekering; coördinatie met de FET-SOA en de TVS blijft)* | back-up-bescherming alleen met een geverifieerde combinatie (fabrikantgegevens, REVIEW-002 M4) | schematic |
| O-30 | Isolatorkanaal voor SYNC | CA-IS3742 (2/2) is vol met TX, DE, RX en HB; SYNC vraagt een vijfde kanaal of een andere aanpak (capability, F-14). **Voorstel rev. A:** SYNC niet over de barrière, trigger via een broadcast-frame (ADR-0003 optie A); de SYNC-lijn blijft doorgelust in de daisy. Veto mogelijk | ADR-0003-aanvulling |
| O-31 | Bereik en resolutie van CH11 | maximum 10P1S bij 16 V = 267 A; **±400 A is nu afgeleid**: 16 V RMS met −5 % weerstanden geeft 393 A piek (`test_ch11_400_a_target…`); CH11 mogelijk in de MSP (C-06); moet ook de 3 A van de topologietest oplossen (TS-VER-07) | CH11-keuze |
| O-32 | ESR en capaciteit van de HiCap | DC-ESR van beide modules parallel meten met een stroomstap bij beperkte stroom (bijv. één 0,6 Ω-paar via een handschakelaar, eerst bij verlaagde spanning; spanning Kelvin op de modulepolen met de scoop, stroom met de stroomtang; ESR ≈ ΔV/ΔI direct na de stap). C uit dV/dt bij bekende stroom. Fabrikantgegevens als die er zijn. Bepaalt het dimensionerende afschakelvermogen (≥ 2,8 mΩ → accu) | O-06, TS-PROT-08 |
| O-34 | Bruikbaar montagevlak en layout | vlakke maat binnen groef, bevestigingspunten en randen (HW-05); werkelijke maten en lipbreedte van de weerstanden (HW-01). **10 cartridges passen fysiek** (indeling 3 + 2 × 2 + 3, foto's 12-12-2026; TS-MECH-06). Nog: definitieve posities, bevestiging en lipposities via de 3D-scan | zagen/boren, layout |
| O-35 | FET-koelpad in de layout | met de PCB boven het paar bestaat het thermal-pad-pad naar het koellichaam (ADR-0002) niet vanzelf: PCB-koper (1,4 W per FET bij ≈ 2 mΩ), een beugel, of een apart profiel (dan TS-SAFE-12). Geen redesign zonder meting. Rev. A: PCB-koper, geen beugel; **na HDA2-01: DNP-thermische interface reserveren** (CA-33, HW-004 §4 optie B). *13-12: B.Mask-vensters in de layout (HW-007); 28 A × 2 mΩ = 1,57 W per FET, IR-meting vóór stap 3. 15-12: koelribreservering onder de FET's (HW-014 §4); meet ook de in- en uitgaande luchttemperatuur (HW-014 §7)* | layout, proto |
| O-33 | HiCap in 10P1S na een vastgelopen FET — **Vincent 18-12: de HiCap-startmotorproef wordt een eigen module die met dit systeem samenwerkt; geen vraag voor de bestelling van 16-01** | detectie en reactie door de MCB (HW-017 §7): stroom terwijl uit / CH11 / NTC → afbreken, gezonde cellen aan (R3), melding "open de scheider". Toelating in het testprofiel: **besluit Vincent** | TS-SAFE-11 |
| O-36 | Geïsoleerde NTC op de weerstand | de NTC ligt op CHASSIS-potentiaal (TS-SAFE-12): type met isolatie en spanningsvastheid kiezen; telt mee in de isolatiebewaking | layout, proto |
| O-37 | 3D-scan van de assemblage | contour, montagegaten, bus- en lipposities, mechanische steun en de printlengte (rev. A heeft 92 mm nodig, HW-002 §6) | layout |
| O-38 | Primaire 3,3 V tijdens RS-485-zenden | LDO 0,51 W bij 40 mA (aanname) × θJA 212,1 °C/W (SBVS186H) = **108 K**: niet acceptabel bij continu zenden (HDA2-03). Aanvaard: 4 × 100 Ω (≈ 40 K), schema na de sync (CA-35, D-12); daarna O-42 | proto |
| O-39 | TVS-clamp bij foutstroom | SMCJ26CA (cel) en de MSP-TVS: V_C boven 35,7 A onbekend. Pulscurve + meting bij beperkte stroom, dan extrapolatie met marge (HDA2-04). **Prototypeblocker** | TS-PWR-05, freeze #3 |
| O-40 | Besluiten architectuursynchronisatie | D-01…D-15 en conflicten C-01…C-17 (`docs/sync/SYNC-001-architectuursynchronisatie.md` §4–5) | MSP, D-12 |
| O-41 | Spanningsvastheid 0603-1 MΩ | transiënten tot ~80 V over de topweerstand van de knooppuntdeler (HDA2-02; de stroom is wel begrensd) | schematic review |
| O-42 | 3V3_SYS-stroom | meten bij RS-485-TX, dubbele terminatie, bias en DE vast hoog; bij te weinig marge: kleine buck | proto |
| O-43 | R102 als tuningpart | 2,2 / 4,7 / 10 Ω op de prototypes; de laagste waarde met aantoonbare V_DS-marge (HDA2-01) | proto |
| O-44 | MSP-FET: SOA en body-diode | SOA bij ~70 A/FET voor µs aan de clampspanning; V_F van de body-diode (venster TS-MSP-06) | D-03 |
| O-45 | Isolatieschakelaar | part met I_th ≥ 278 A, I_cw, DC-geschiktheid, hulpcontact (D-06, TS-ISW-01) | MSP-interlock |
| O-46 | RCM-haalbaarheid | positiefout en DC-verzadiging van een sommatiekern bij 280 A (ADR-0012) | D-05 |
| O-47 | Donorkarakterisering | M-DON-1…11 (HW-006); **LCR-meter ontbreekt** in `capabilities.md` (ook nodig voor TS-EMC-01) | ADR-0014 |
| O-48 | Koperdikte LC200 | 1 oz ↔ 2 oz: kosten via offerte (O-07); 1 oz geeft 2 W koperverlies per cel (HW-004 §3) | layout |
| O-49 | Volledige elektrische build | **lokaal geïmplementeerd**: `tools/check_all.sh` (pytest incl. netlijstvergelijking, ruff, generator-determinisme, KiCad-ERC; zonder kicad-cli [WARN] + exitcode ≠ 0). Open: een CI-runner op Gitea | — |
| O-50 | Modusbewuste balanscontrole | C·dV/dt-term in TS-MEAS-05 voor CAPACITIVE/FILTER (TS-RLC-02) | firmware |
| O-51 | Grenzen meetbrug isolatieschakelaar | i_lek en V_down bij één fout (D-08, TS-ISW-03) | HW-005 |
| O-52 | Budget | herbeoordelen met de MSP, de isolatieschakelaar en de optionele RCM (C-03, D-14) | systeem-BOM |

## Eerstvolgende stap (prioriteit volgens HDA-001; aangevuld na SYNC-001)
**13-12-2026:** eerst de besluiten van de gebruiker over de architectuursynchronisatie (O-40). Geen LC200-schemawijziging en geen MSP-schema vóór die besluiten (D-12).

Geen nieuwe functionaliteit. Eerst metingen aan wat er is of binnenkomt:
1. donormateriaal inventariseren (O-25);
2. weerstanden karakteriseren (O-26, O-20, design-freeze #4), met als eerste de maten (HW-01) en het bruikbare vlak (O-34);
3. ESR van de HiCap bepalen (O-32);
4. het GoodWe-koellichaam meten (O-27, TS-THERM-05); de massa is al gewogen (2,2 kg).

Componentselectie en het KiCad-schema voor één cel zijn gestart: LC200 rev. A (HW-002, 12-12-2026). Volgende stap:
schemareview per blad, daarna de 3D-scan (O-37) en de definitieve layout. Open verificatiepunten die wachten op nog
niet ontvangen hardware zijn geen non-conformities (HDA-001).
