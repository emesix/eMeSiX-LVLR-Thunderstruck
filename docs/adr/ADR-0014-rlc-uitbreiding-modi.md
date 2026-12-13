# ADR-0014 — Optionele RLC-uitbreiding en bedrijfsmodi RAW / FILTER / CAPACITIVE / INDUCTIVE

Status: **Voorgesteld** (sync 13-12-2026). Model: `src/thunderstruck/rlc_modes.py`. Donorinventaris: HW-006.

## Besluit (voorstel)
1. **RAW is de referentie.** Alleen RAW geeft de ongefilterde startmotorbelasting waarvoor het instrument bestaat
   (`test_only_raw_is_the_starter_reference`). Een RLC-element **beïnvloedt de primaire belasting nooit permanent**:
   het wordt expliciet bijgeschakeld (klem of brug), met een modusregistratie in het testprofiel.
2. Rev. A voorziet alleen in een **aansluitpunt** op de busbars, geen componenten (D-13).

## Invloed per modus

| Modus | Effect op de DUT-stroom na een laststap | Gevolg voor de meting | Gevolg voor de beveiliging |
|---|---|---|---|
| RAW | τ = L_lus / R ≈ 17 µs (1 µH, 0,0575 Ω) | referentie | als nu |
| FILTER | HF-demping; kantelfrequentie f = 1/(2πRC) moet ruim boven de bandbreedte van belang liggen | kleine KCL-term C·dV/dt | snubber helpt de TVS |
| CAPACITIVE | een voorgeladen C levert de stap; de bronstroom volgt met τ = C·(R_bron ∥ R_last) (10 mF: 24 µs) | **CH11 ≠ Σ cellen** met C·dV/dt (1 V/ms op 10 mF = 10 A): de balanscontrole TS-MEAS-05 moet de modus kennen | precharge (ADR-0013) en ontlaadpad verplicht |
| INDUCTIVE | τ = (L_lus + L_add)/R; 10 µH → 191 µs | trager stroomfront, groter dI/dt-verschil tussen CH11 en cellen | **½·L·I² bij uitschakelen**: 0,39 J bij 10 µH en 280 A. Een eigen bidirectionele clamp over de spoel is verplicht; die energie mag niet naar de cel-TVS'en |

## Donorspoelen
De magnetica van een omvormer van 2,5 kW zijn ontworpen voor ~11 A RMS (P/V bij 230 V); de bank voert 280 A.
Zonder een **gemeten** verzadigingsstroom wordt geen donorspoel in het hoofdpad toegelaten
(`inductor_usable_at` weigert ongemeten waarden). Realistisch inzetgebied: één cel (≤ 28 A) of 1P10S/2P5S.
