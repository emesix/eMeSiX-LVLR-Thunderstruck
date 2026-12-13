# HW-006 — GoodWe-donorhardware: inventaris, meetplan en hergebruik (13-12-2026)

Aanvulling op HW-001. **Geen enkele componentwaarde is ingevuld**: niets is gemeten en waarden worden niet verzonnen.
`rlc_modes.DONOR` weigert berekeningen met ongemeten donorparts (`test_donor_parts_refuse_unmeasured_values`).

> **Veiligheid vóór het meten:** DC-link-condensatoren van een omvormer kunnen lang na het loskoppelen nog geladen
> zijn. Eerst de spanning meten, daarna gecontroleerd ontladen via een weerstand. Pas dan aanraken of meten.

## 1. Inventaris

| Categorie | Gemeld | Status | Bekend |
|---|---|---|---|
| Grote spoelen | **3** (sync 13-12-2026); HW-001 noemde ringkernspoelen, o.a. 141-10030-03 | niet gekarakteriseerd | niets |
| DC-link-condensatoren | ja | niet gekarakteriseerd | opdruk nog aflezen |
| Overige elektrolytische condensatoren | ja | idem | — |
| Filmcondensatoren | ja | idem | — |
| X- en Y-condensatoren | ja | idem | — |
| Vermogenshalfgeleiders | ja (op de defecte inverterprint) | idem | typenummers nog aflezen |
| Stroomsensoren | ja | idem | — |
| Temperatuursensoren | ja | idem | — |
| Vermogensweerstanden | ja | idem | — |
| Mechanisch | koellichaam 2,2 kg [F], kast, bevestigingsmiddelen, GHX5-32P, HF-LPB100 | HW-001 | — |

## 2. Meet- en karakterisatieplan
Middelen volgens `capabilities.md`: labvoeding 60 V / 10 A, RD6006, scoop + stroomtang, multimeter. **Een LCR-meter staat
niet in de lijst**, terwijl TS-EMC-01 en dit plan er een nodig hebben. Alternatief: L uit V = L·dI/dt met een
stroomstap van de labvoeding en de scoop; C uit de laadcurve via een bekende weerstand (τ = RC).

| ID | Onderdeel | Meting | Methode | Waarvoor |
|---|---|---|---|---|
| M-DON-1 | alle | opdruk, typenummer, foto, maten | visueel → datasheet zoeken | VERIFY-basis |
| M-DON-2 | spoelen | L (laag signaal), DCR (vierdraads) | LCR-meter, of dI/dt-methode | INDUCTIVE-modus |
| M-DON-3 | spoelen | **I_sat**: L bij oplopende DC-bias tot de daling volgens het gekozen criterium | labvoeding 10 A + dI/dt-puls; boven 10 A alleen met de HiCap via een LC200-paar, stroombegrensd | of een spoel ooit in het hoofdpad mag (280 A) |
| M-DON-4 | spoelen | temperatuurstijging bij DC | stationair, NTC | continue rating |
| M-DON-5 | elko's / DC-link | C, ESR, lekstroom bij de nominale spanning (opdruk), spanning vóór aanraken | laadcurve, stroomstap | CAPACITIVE-modus, precharge-proef |
| M-DON-6 | filmcondensatoren | C, spanningsrating (opdruk) | LCR / laadcurve | FILTER, snubbers |
| M-DON-7 | X/Y-condensatoren | C, klasse (opdruk) | idem | **niet** tussen DUT en CHASSIS (§3) |
| M-DON-8 | halfgeleiders | typenummer → datasheet (V_DS/V_CE, R_DS(on)) | opdruk | waarschijnlijk 600 V-klasse; zie §3 |
| M-DON-9 | stroomsensoren | typenummer, bereik, voeding | opdruk/datasheet | eventueel RCM-proef (niet primair) |
| M-DON-10 | NTC's | R bij twee temperaturen, isolatie | multimeter, isolatietest | busbar/schakelaar-bewaking |
| M-DON-11 | vermogensweerstanden | R vierdraads, opdruk | multimeter | precharge/ontlaadpad |

## 3. Hergebruik (voorlopig oordeel)

| Toepassing | Kandidaat | Oordeel |
|---|---|---|
| INDUCTIVE in het hoofdpad (280 A) | donorspoelen | **onwaarschijnlijk**: een omvormer van 2,5 kW is ontworpen voor ~11 A RMS (`test_donor_inverter_magnetics…`). Alleen met een gemeten I_sat ≥ 1,2 × I (`inductor_usable_at`) |
| INDUCTIVE per cel of in 1P10S/2P5S (≤ 28 A) | donorspoelen | kansrijk na M-DON-2/3 |
| CAPACITIVE | DC-link-elko's | spanning ruim voldoende (opdruk aflezen); beperkend zijn de ESR en de rimpel-/pulsstroom bij honderden A [V]; precharge + ontlaadpad verplicht (ADR-0013) |
| FILTER / snubbers | filmcondensatoren | geschikt type; waarde na de meting |
| EMC-filter AUX | X-condensatoren, kleine spoelen | mogelijk |
| Y-condensatoren | — | **niet tussen DUT en CHASSIS**: die maken van het zwevend bewaakte chassis een AC-koppeling en vervuilen de IMD-meting (O-24, TS-SAFE-12) |
| MSP-trappen | donor-halfgeleiders | onwaarschijnlijk: hoogspanningsklasse betekent een veel hogere R_DS(on) dan nodig. Pas na M-DON-8 |
| Precharge / ontlaadpad | donorvermogensweerstanden | kansrijk na M-DON-11 (pulsenergie VERIFY) |
| RCM | donorstroomsensoren | alleen als proef; de eis (mA bij 280 A) haalt een gewone inverter-Hall-sensor naar verwachting niet [V] |

## 4. De vier bedrijfsmodi
Zie ADR-0014 voor de effecten op meting en transiënten. Samengevat: **RAW** = referentie; **FILTER** = kleine KCL-term,
helpt de TVS; **CAPACITIVE** = de bronstroom wordt afgevlakt (τ 24 µs bij 10 mF) en de balanscontrole moet C·dV/dt kennen;
**INDUCTIVE** = trager front, 0,39 J extra uitschakelenergie bij 10 µH / 280 A, eigen clamp verplicht.
