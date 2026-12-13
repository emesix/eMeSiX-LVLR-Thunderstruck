# ADR-0011 — Main Switching PCB (MSP): tweepolige elektronische hoofdschakelaar

Status: **Voorgesteld** (architectuursynchronisatie 13-12-2026, SYNC-001). Wacht op het besluit van de gebruiker
over conflict C-01 (D-01). Uitwerking: HW-003. Model: `src/thunderstruck/msp.py`, `tests/test_msp.py`.

## Context
Tot nu toe bestond de centrale beveiliging uit een hoofdzekering en een handmatige DC-scheider (ADR-0004 #5,
TS-SAFE-06). Drie situaties bleven daarbij onopgelost of leunden op een bedrijfsbeperking:
1. **10P1S met een vastgelopen cel-FET** (HDA-04): geen seriepartner, dus de accu is in 10P1S verboden en de HiCap is
   OPEN (O-33).
2. **Een bypass stroomafwaarts** (patchkabel over de busbars): geen cel ziet het, alleen de zekering kan onderbreken
   (TS-PROT-08).
3. **Een bolted frame-pad** als het chassis toch geaard raakt én de andere DUT-pool geaard is (SFA-001): alleen de zekering
   kan onderbreken.

## Voorgesteld besluit
1. Een **afzonderlijke centrale module** tussen de isolatieschakelaar en de busbars, met een **bidirectionele trap in
   elke pool** (aanvoer en retour). Elke trap bestaat uit back-to-back N-MOSFETs met common source, N parallel per positie.
2. **Twee trappen, geen één**: een enkele trap met één kortgesloten FET geleidt nog in één richting via de body-diode
   van de andere FET (`test_one_stage_alone_is_not_single_fault_safe`). Met twee trappen in serie blokkeert elke
   enkelfout beide richtingen (`test_every_single_fet_fault_still_blocks_both_directions`).
3. **De MSP schakelt in normaal bedrijf stroomloos.** Hij sluit voordat de cellen de laststap maken en opent pas nadat
   de cellen uit zijn. Laststappen en pulsvorm komen uitsluitend van de cellen. Onder last onderbreekt de MSP alleen bij een fout.
4. **Hardware-interlock** (AND van actief-hoge "ok"-signalen, default uit) op beide trappen. Hetzelfde signaal gate de
   HEARTBEAT naar de cellen. Daarmee is de gemeenschappelijke hardware-interlock van TS-SAFE-04 ingevuld zonder
   wijziging aan de LC200 (`test_interlock_default_is_off…`).
5. **Functioneel uitschakelen ≠ galvanische scheiding.** Een uitgeschakelde MSP heeft lekstroom, kan kortsluiten en
   heeft geen luchtspleet. Scheiding voor herstel, patchen en onderhoud gebeurt met de mechanische isolatieschakelaar (HW-005).
6. **Pre-arm diagnose** van alle 16 gatepatronen met de cellen uit en een gedefinieerde last (ontlaadpad). Bij DC blijft
   een kortgesloten FET die in die polariteit alleen als diode meedoet latent, maar dan blokkeert het systeem die polariteit
   wél. De fout wordt gevonden zodra de andere polariteit of AC wordt aangeboden (`test_dc_diagnosis…`, `test_ac_diagnosis…`).
7. Snelle overstroomtrip uit een **shunt** (zelfde patroon als de LC200), niet uit de fluxgate.

## Gevolgen
- De zekering blijft nodig: voor fouten stroomopwaarts van de MSP en als de MSP zelf kortsluit (dubbele fout,
  `test_a_double_fault_can_conduct`).
- Twee nieuwe zwevende domeinen (C-15, D-10).
- Verlies en warmte: bij het voorbeeld N = 8 en 278 A ≈ 39 W per trap. Dat vraagt een **eigen koellichaam**, verbonden met CHASSIS (TS-SAFE-12).
- TS-SAFE-11 (accu niet in 10P1S) blijft gelden **tot de MSP fysiek gekwalificeerd is** (C-16).
- Budgetimpact onbekend (C-03).

## Niet besloten
FET-type en aantal (D-03), tripdrempel (D-04), koellichaam, CH11-integratie (D-09), netnamen (D-10).
