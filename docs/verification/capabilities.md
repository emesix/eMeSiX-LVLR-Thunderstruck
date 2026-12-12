# Beschikbare verificatiemiddelen en proportionaliteit

Vastgelegd op 09-12-2026. De SFA en de verificatieplannen gaan uit van **deze** middelen, niet van een
kortsluitlaboratorium.

| Middel | Status | Bruikbaar voor |
|---|---|---|
| Labvoeding 60 V / 10 A max (stroombegrensd) | aanwezig | topologietest, fault-injectie, functionele beveiligingstests (**instellen op ≤ 16 V**) |
| RD6006 | aanwezig | testbron topologieverificatie (5 V / 3 A) |
| Acculader 24 V / 4 A | aanwezig | **geen DUT in rev. A** (nominaal 24 V > 16 V, HDA-06); alleen voor het laden van een accu buiten het instrument |
| Auto-accu 100 Ah | aanwezig | realistische startmotorbron. De enige bron zonder praktische energie- of stroomgrens |
| HiCap 2 × 16 V / 100 F (parallel) | besteld | primaire DUT; energiebeperkt (~25,6 kJ), maar op zekeringtijdschaal een stijve bron. ESR en C bepalen (O-32) |
| Oscilloscoop + stroomtang | aanwezig | transiënten, schakelgedrag, pulsprofielen |
| 3D-printer | aanwezig | frames, mallen |
| GoodWe-omvormer (koellichaam, kast) | **aanwezig, gedemonteerd**; koellichaam 2,2 kg | thermische karakterisering, dock (HW-001) |
| 20 × 1,2 Ω / 100 W | onderweg | acceptatietest |
| Oude energiemeter | aanwezig | donor: Santon, latching relais, shunt, koper (O-25) |
| GoodWe-donordelen | aanwezig | lastscheider GHX5-32P (≤ 25 A), ringkernspoelen, HF-LPB100 WiFi-UART + antenne (HW-001) |

## Principe: verification proportionality
*Gebruik fabrikantbewijs waar mogelijk, berekeningen waar verantwoord en fysieke beproevingen waar noodzakelijk.*

| Te verifiëren | Bewijsklasse | Waarom |
|---|---|---|
| Afschakelvermogen van de hoofdzekering (kA DC) | **fabrikantgegevens**, mits ze de toepassingscondities dekken (DC, spanning, tijdconstante) | een kA-beproeving is niet mogelijk en niet nodig |
| Kortsluitstroom en piekstroom | berekening (model) + R_i/L meten met beperkte stroom | parameters zijn meetbaar zonder kortsluiting |
| ESR van de HiCap | gecontroleerde karakterisering: stroomstap bij beperkte stroom (O-32), fabrikantgegevens als die er zijn | geen destructieve kA-beproeving (HDA-05) |
| Isolatiebewaking, hardware-interlock, latch, zoemer | **fysieke fault-injectie** met de stroombegrensde labvoeding en testweerstanden | functioneel volledig te bewijzen |
| Thermisch management en inhibit | fysieke meting (pulsen + continu) | goedkoop en beslissend |
| Afschakelgedrag bij maximale foutstroom | **niet fysiek**: berekening + fabrikantgegevens | buiten de beschikbare middelen. De functionele test bewijst dit niet; dat staat expliciet als restonzekerheid |
| Topologieverificatie | model + meting met echte patchkabels en bewust aangebrachte fouten | |
| TVS-gedrag bij foutstroom | datasheet-pulscurve + meting bij beperkte stroom, daarna extrapolatie met marge | |
