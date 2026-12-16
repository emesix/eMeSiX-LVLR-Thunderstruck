# HW-015 — LC200 RC2: release candidate voor de Final Design Review (16-12-2026)

Status: **kandidaat, geen vrijgave.** Opdracht van Vincent (15-12, nachtmandaat): het RC2-ontwerp zelfstandig afronden
richting fabricagevrijgave, binnen de vastgelegde architectuur. Dit document is de ingang voor de onafhankelijke Final
Design Review (FDR). Geen bestelling, geen merge, geen scope-uitbreiding, geen nieuwe architectuur. Dit document claimt
geen compliance en geen productierijpheid.

Kandidaatcommit: zie §9 (de commit die dit document en de gerouteerde printen bevat).

## 1. Leeswijzer
| § | Inhoud | Bron in de repo |
|---|---|---|
| 2 | Routing: werkwijze en resultaat (DRC, ERC, pariteit) | `layout_rc2_power.py`, `layout_rc2_ctrl.py`, `maze_rc2.py` |
| 3 | Stroomcapaciteit: koper, vernauwingen, via-arrays | `copper_rc2.py`, `test_copper_rc2.py` |
| 4 | Design for Rework: beoordeling van de hele print | HW-008, HW-011, dit § |
| 5 | Productievoorbereiding: BOM, footprints, voorraad, fabricagepakket | `bom_rc2.py`, `fab_rc2.py`, `test_bom_rc2.py` |
| 6 | Afwijkingen van eerdere eisen | dit § |
| 7 | Bevindingen A/B/C/D en de orderstops met acties | dit § |
| 8 | Bewezen, aangenomen, nog fysiek te verifiëren | dit § |
| 9 | Reproductie en kandidaatcommit | dit § |

Klassen (opdracht Vincent): **A** orderstop · **B** herstelbaar via rework · **C** fysieke kwalificatie nodig ·
**D** toekomstige optimalisatie.

## 2. Routing
<<ROUTING>>

## 3. Stroomcapaciteit van het koper (RA-002 M4)
Model: IPC-2221, ΔT = 20 K (ASSUME), k = 0,048 buiten en 0,024 binnen. De breedtes worden **gemeten op de gevulde
zones van de gerouteerde print**: `copper_rc2.necks` snijdt elke vernauwing met een lijn en telt alleen het koper van
het juiste net (even-oneven op de gevulde polygonen, dus gaten en doorsnijdingen door sporen tellen niet mee).
Parallelle paden tellen op. Stroom: 28 A per cel (REQ), 60 % over één draadpaar waar de stroom zich verdeelt
(`WIRE_SHARE`, ASSUME).

<<COPPER>>

**Koperopbouw.** Met 1 oz buiten / 0,5 oz binnen (de JLCPCB-standaard voor 4 lagen) zijn vier vernauwingen te krap
(`test_default_stack_is_insufficient`). Met **2 oz buiten / 1 oz binnen** is alles in orde. Dit is een voorstel
(`STACK = "2oz/1oz"`, PROPOSED). Beschikbaarheid en meerprijs van deze opbouw bij JLCPCB zijn **VERIFY** en een besluit
van Vincent (orderstop A-3).

**Wat dit model niet zegt.** IPC-2221 is een vuistregel voor een enkel spoor in stilstaande lucht. De print hangt boven
een koellichaam met luchtkanaal (HW-014 §5), de FET's (1,57 W elk) en de shunt warmen het koper lokaal op. De
temperatuur van de stroombaan is daarom een kwalificatiemeting (C-1, O-35), geen rekenresultaat.

## 4. Design for Rework: beoordeling
HW-008 legt de regels vast, HW-011 de implementatie per blok (§3) en de compliancematrix D1–D23 (§4, getest in
`test_hw011_matrix.py`). Hier de beoordeling van de **gerouteerde** print op de zeven punten van de opdracht.

| Punt | Beoordeling | Voorzieningen | Restrisico |
|---|---|---|---|
| Functieblokken isoleren | Alle zes blokken zijn apart te scheiden zonder snijden (HW-011 §3). Driver: R105/R106/R107. Trip-keten: R520–R527. Voedingen: R407/R408. Meting: R206. | 17 scheidingspunten (HW-008 §5) | VREF heeft geen 0 Ω (bewuste afwijking, HW-011 §1) |
| Signalen onderbreken en omleggen | Elke MCU-lijn heeft een serieweerstand aan de vermogensprintzijde (R3); een bodgedraad gaat van het pad van de weerstand naar een testpad. Reserve-I/O J603 op de controller. | R520–R527, J603, 39 testpads | Sporen op In2 zijn niet bereikbaar: zie de laatste rij |
| Kritieke onderdelen vervangen | Q101/Q102 (HSOF-8) en RS101 liggen op massief koper. Hete lucht met voorverwarming is nodig. U101, U201–U203, U501–U503 zijn SOT-23/SOIC/TSSOP: standaard rework. | Geen via-in-pad (router verbiedt het, `maze_rc2`) | Klasse 1 (HW-008 §2): koper en via's onder de FET's zijn niet herstelbaar |
| Passieven toevoegen | DNP-footprints: snubber R104/C103 (D4, nu met een vast spoor C103.1 → R104.2), /CLR-RC C527 (D6), POR-preset D502/R529/C509 (D23), NTC TH601 (D19), 78xx-module U403 (D17) | 6 DNP-groepen | — |
| Vermogenskoper versterken | De stroombanen liggen binnen keep-outs (`current_paths`): geen signaalsporen door PWR_A/PWR_B op B.Cu, niet door de pockets op In2/B. De B.Mask-vensters CA-33 onder Q101/Q102 laten blank koper vrij (thermisch pad, of verdikken met soldeer/koperband). | CA-33-vensters, keep-outs | Soldeer op de vensters verandert de hoogte van het thermische pad: alleen na meting |
| Bereikbaarheid van testpunten | **Op de werkbank:** alle 39 testpads, 26 op de vermogensprint en 13 op de controller (HW-011 §2). **In de stack (RA-002 M7):** zes testpads aan de onderzijde, ≤ 3 mm van een lange rand, zijwaarts te prikken via het open luchtkanaal (HW-014 §5): TP101 `GATE`, TP106 `ISO_DRV_GND`, TP201 `I_FAST`, TP405 `ISO_AGND`, TP501 `OC_N`, TP510 `GATE_CMD`. V_DS(Q101) meet je tussen toren L (RES_LO) en TP106. | `test_stack_test_pads_are_reachable_from_the_long_sides` | Afwijking van RA-002 ("bovenop", §6). Prikbaarheid in de stack is C-4 |
| Fouten in binnenlagen herstellen | In1 is alleen het ISO_AGND-vlak (LT_POWER, geen sporen). Een fout in In1 is een kortsluiting naar het vlak: niet herstelbaar, wel meetbaar via TP405. In2 draagt signalen. Een onderbroken In2-spoor is te overbruggen tussen de twee via's of pads aan de uiteinden, met een draad aan de buitenkant. Elk In2-spoor eindigt op een via of pad aan de buitenkant (geen blinde of begraven via's). | Doorgaande via's 0,5/0,25 | Een kortsluiting tussen twee In2-sporen is niet herstelbaar: kans klein (0,15 mm ontwerpregel, JLCPCB-minimum 0,09, VERIFY) |

**Toegevoegd in deze ronde (zonder architectuurwijziging):**
- zes testpads in de stack (M7, hierboven);
- vaste spoorverbinding van de DNP-snubber: alleen nog plaatsen, geen bodge (D4);
- een via naar de binnenlagen bij elke tap waar het F.Cu-koper wordt afgesneden (R103.2 naar ISO_GND);
- een koperring van r 3,25 mm rond de controllergaten (RA-002 m7, §6).

## 5. Productievoorbereiding
### 5.1 BOM, voorraad, footprints
`bom_rc2.py --fetch` haalt per BOM-regel de JLCPCB-gegevens op (API, alleen LCSC-nummers). De snapshot staat in
`kicad-rc2/<print>/bom/*_stock_jlcpcb.csv` (16-12-2026). De tests werken offline op die snapshot (`test_bom_rc2.py`):

| Controle | Resultaat 16-12 | Test |
|---|---|---|
| Elk LCSC-nummer bestaat | 35 (vermogensprint) + 24 (controller) regels, alle gevonden | `test_every_lcsc_line_is_in_the_snapshot_and_found` |
| Voorraad ≥ 2 × 15 sets (`MARGIN`, ASSUME) | geen tekort. Het krapst: TLV1704AIPWR 277 (nodig 30), STM32C031K6T6 815 (30), BVS-M-R0005-1.0 2407 (30), IPT012N08N5 2170 (60) | `test_stock_covers_15_sets_twice` |
| JLCPCB-model = MPN in de BOM | alle regels | `test_jlcpcb_model_and_package_match_the_bom_mpn_and_footprint` |
| JLCPCB-behuizing past bij de footprint | alle SMD-regels. J601 (PZ1.27) en PS401 (SIP-4) alleen op tekening (HW-011 §5) | idem |
| Onderdelen zonder LCSC-nummer | J101–J107, J201/J202, J701A/B, J702A/B, J303: handmontage, keuze of footprint open (§7) | `test_parts_without_lcsc_are_the_known_hand_parts` |

Voorraad verandert dagelijks: opnieuw ophalen vlak voor een bestelling.

**Polariteit en pinout.** De pinout van de vermogens- en isolatieonderdelen is in RC1 tegen de fabrikantdocumenten
gecontroleerd (HW-007 §4.1: IPT012N08N5, BVS-M, B2412S, CA-IS3742LN). De nieuwe RC2-onderdelen (TLV1704, SN74LVC1G74,
74LVC1G11, INA181, TLV9064, UCC27511, SP3485, TPS709, STM32C031) gebruiken de KiCad-bibliotheeksymbolen en
-footprints (IPC-7351). De netlijst is gelijk aan de layout (pariteit in de DRC). Een onafhankelijke controle van
pin 1 en de pinfunctie per IC tegen de datasheet is een **FDR-punt** (§7, A-7).

### 5.2 Fabricagepakket (voorlopig)
`fab_rc2.py` schrijft per print naar `hardware/lc200/kicad-rc2/fab/<print>/`:
- Gerbers en boorbestanden (zip);
- JLCPCB-BOM en CPL;
- assemblagetekeningen voor boven- en onderkant.

Het script stopt als de BOM en de CPL niet dezelfde referenties hebben (min de handgesoldeerde onderdelen).

<<FAB>>

**Fabricageregels (JLCPCB, VERIFY bij de offerte):**

| Regel | Ontwerp | Opmerking |
|---|---|---|
| Via | 0,5 / 0,25 mm (vermogensprint), 0,6 / 0,3 (controller) | RA-002 m9 |
| Koper tot rand | 0,5 mm | RA-002 m9; pours 0,6 |
| Spoor / afstand | 0,2 / 0,15 mm (signalen) | |
| Koperopbouw | 2 oz buiten / 1 oz binnen voorgesteld | A-3 |
| Dikte | 1,6 mm | stack-maat (HW-014) |

## 6. Afwijkingen van eerdere eisen
| Eis | Afwijking | Reden | Risico |
|---|---|---|---|
| RA-002 M7: testpads "bovenop" | onderzijde, ≤ 3 mm van de lange rand | De bovenkant ligt 10 mm onder de controller. Het luchtkanaal onder de print is langs beide lange zijden open (HW-014 §5) | Prikbaarheid fysiek controleren (C-4) |
| RA-002 m7: koperring 4 mm rond de controllergaten | **r 3,25 mm** = M3-cilinderkop r 2,75 + 0,5 | Met r 4 plaatst de controller niet meer (D402 vindt geen plek); de afstandhouders zijn van nylon | Geen elektrisch risico (nylon); marge tot een metalen kop 0,5 mm |
| RA-002 M2: freesgleuf tussen PS401 pin 2 en 3 | niet gedaan | De koperafstand tussen de pads is 0,75 mm; een gleuf is minstens ~1 mm breed (JLCPCB, VERIFY) | Functionele isolatie < 100 V (ADR-0002); geen orderstop (RA-002) |
| Signaalspoor 0,25 mm | 0,2 mm | Routeerruimte in het dichte signaalveld | Geen (mA-signalen) |
| Supply-spoor 0,4 mm | 0,3 mm | idem | 12V_ISO < 0,1 A (PS401 1 W) |

## 7. Bevindingen en orderstops
<<FINDINGS>>

## 8. Bewezen, aangenomen, nog fysiek te verifiëren
<<PROVEN>>

## 9. Reproductie en kandidaatcommit
<<REPRO>>
