# ADR-0008 — LC200-identificatie, manufacturing registry en status-LED

Status: **Aanvaard** (gebruikersbesluit 09-12-2026). Vervangt ADR-0007 §6 (positie-token vervalt).
Referentiemodel: `src/thunderstruck/identity.py`, `discovery.py`. Regressietests: `tests/test_identity.py`.

## Besluit: drie identiteiten plus een adres, bewust van elkaar ontkoppeld

| Identiteit | Voorbeeld | Eigenschap | Waarvoor |
|---|---|---|---|
| STM32-UID | 96 bit | onveranderlijk, in silicium | secundair: detecteert gekopieerde records |
| **eMeSiX-serienummer** | `LC200-000012` | eenmalig toegekend bij productieprogrammering | **primair**: eigenaar van de kalibratie en de levensloop |
| Logische positie | `CH04` | vrij te configureren in de controller | patchpanel, UI |
| RS-485-adres | 1…247 | vluchtig, toegekend door discovery | alleen transport |

Er is **geen hardware voor fysieke positieherkenning**. Een module vervangen gaat zo: plaats de nieuwe module
(bijv. 000012 in plaats van 000004), en de controller koppelt CH04 aan LC200-000012. De nieuwe module houdt haar
eigen kalibratie, en de vervanging wordt in de instrumenthistorie vastgelegd.

## Productieprogrammering
- Het **centrale register** (JSON van de provisioningtool) geeft oplopende serienummers uit en **hergebruikt ze nooit**, ook niet na afkeur. Opnieuw programmeren van dezelfde chip (zelfde UID) levert hetzelfde serienummer op (idempotent).
- Het **manufacturing record** staat in de bovenste flashpagina en is **write-once**: magic `EMXM`, versie, product, serienummer, HW-revisie, productiedatum, UID, kalibratierevisie en -datum, plus **CRC32**. De bytelayout staat vast in `identity.py` (little-endian) en de firmware moet die exact volgen.
- Het **kalibratierecord** staat in de pagina daaronder: magic `EMXC`, **serienummer**, revisie (alleen oplopend), datum, coëfficiënten, CRC32. Een kalibratie voor een ander serienummer wordt geweigerd.
- Een **firmware-update** wist en beschrijft alleen het applicatiegebied. Een image dat de gereserveerde pagina's raakt, wordt geweigerd. De bootloader en het updateformaat moeten dat afdwingen (O-19: flashpagina's en optiebytes per gekozen STM32 verifiëren).
- **Bootcontrole** (module blijft uit bij elke fout): `NOT_PROVISIONED`, `MFG_CORRUPT`, `UID_MISMATCH` (record gekopieerd naar een andere chip), `CAL_CORRUPT`, `NOT_CALIBRATED`, `CAL_SERIAL_MISMATCH`.
- **Label**: een QR-code met het serienummer plus het leesbare serienummer op elke module.

## RS-485-discovery met afhandeling van botsingen
Opdrachten: `SEARCH(prefix, len)`, `ASSIGN(uid, addr)`, `PING(addr)`. Alle niet-geadresseerde modules waarvan
de UID met het prefix begint, antwoorden in hetzelfde tijdslot.
- Krijgt de master een **CRC-fout** (botsing), dan splitst hij het prefix in een 0- en een 1-tak (binaire zoekboom).
- Bij **driver-dominantie** op RS-485 komt het frame van één module heel aan terwijl andere ook antwoordden. Een geldig frame bewijst dus niet dat er maar één module in die tak zit. Na elke `ASSIGN` + `PING` wordt **dezelfde tak opnieuw doorzocht**. De discovery eindigt pas als alle takken stil zijn.
- **Identieke UID's** (kloon of emulatie): **detectie is niet gegarandeerd** (correctie CDR-review 09-12-2026).
  Twee modules die bit-identiek en tegelijk zenden, vormen samen één geldig frame, ook op de volle 96-bit UID.
  Maatregelen, oplopend in zekerheid:
  1. **Random nonce** in elk SEARCH- en PING-antwoord. Identieke UID's geven dan verschillende frames, dus meestal een botsing. Een dominante driver kan de botsing nog steeds maskeren, dus dit werkt **probabilistisch**.
  2. PING meerdere keren herhalen (standaard 3×). Dat verkleint de kans op een gemiste botsing, maar sluit hem niet uit.
  3. **Deterministische vangrail buiten de bus**: het aantal gevonden modules en de serienummers worden vergeleken met de configuratie van het instrument (`MISSING`, `DUPLICATE_SERIAL`). De actieve topologietest (ADR-0010) controleert elektrisch hoeveel cellen er reageren.
- Getest met 40 willekeurige modules, UID's die alleen in de laatste bits verschillen, en beide botsingsmodellen. Bij dubbele UID's is getest dat de bus ze **niet** ziet zonder nonce, en wel als vangrail via `Instrument.check`. Met capture is de detectie aantoonbaar probabilistisch.
- Hardware: korte drivercontentie tijdens het tijdslot moet de RS-485-transceiver aankunnen (kortsluitstroombegrenzing, VERIFY in de datasheet).

## Plausibiliteit vóór het armen
De controller vergelijkt de gevonden modules met het register en de configuratie: `DUPLICATE_SERIAL`,
`ADDRESS_CONFLICT`, `UID_MISMATCH`, `UNKNOWN_SERIAL`, `MISSING <pos>`, `UNPLACED`. Bij elke melding wordt het armen geweigerd.

## RGB-status-LED (één per LC200)
| LED | Betekenis |
|---|---|
| uit | geen hulpvoeding |
| groen | ready |
| blauw | load active |
| geel | thermische derating |
| rood | fault latched |
| knipperend blauw | identify |

Rood volgt de **hardware-latch** rechtstreeks (niet alleen de firmware), zodat een vergrendelde fout ook zichtbaar
is als de MCU vastloopt (schematic: latch-uitgang naar het rode kanaal via een OR met de MCU-uitgang).

## Later (geen hardwarekosten)
Levensloop per serienummer: bedrijfsuren, schakelcycli, maximale temperatuur, cumulatieve energie, opgeslagen
in de module (wear-levelled pagina) en gespiegeld in de controller. Niet per positie, maar per fysiek component.
