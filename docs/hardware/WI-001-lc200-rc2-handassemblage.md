# WI-001 — Handassemblage LC200 RC2

Status: **voorlopige procesparameters voor de eerste twee prototypes** (Vincent, 16-12-2026). Dit is geen
handsoldeerprofiel dat Samtec specifiek heeft gekwalificeerd. Na de eerste assemblage leggen we de definitieve
parameters vast. Er is geen ontwerpwijziging nodig.

## Soldeer
- **Tin:** Sn63Pb37 (of Sn60Pb40).
- **Waarom:** Samtec vermeldt beperkte compatibiliteit van de CES-sockets met loodvrije soldeerprocessen (HW-016 §9).
  Loodhoudend tin soldeert bij een lagere temperatuur.
- **Bron temperatuurbereik:** Kester adviseert voor Sn63Pb37 doorgaans een bouttemperatuur van 315–343 °C
  (kester.com).

## Temperaturen

| Onderdeel | Ref. | Bouttemperatuur | Streeftijd per pen |
|---|---|---|---|
| Samtec CES-sockets (onderzijde controller, gesoldeerd op de bovenzijde) | J702A, J702B | 325 °C | 2–3 s |
| Samtec TSW-pinheaders (vermogensprint) | J701A, J701B | 330 °C | 2–3 s |
| SATA-connector, inclusief beide board-lock-pennen | J303 | 330 °C | 2–3 s |
| DC/DC-module | PS401 | 325 °C | 2–3 s |
| SWD-header en overige signaalheaders | J601, J201, J202 | 320 °C | 2–3 s |

PS401 wordt door JLCPCB gemonteerd. De regel voor PS401 geldt alleen bij rework.

De torens (J101, J102, J107) en de soldeerpads van 2,5 mm² (J103–J106) staan niet in de tabel. Hun parameters
leggen we vast bij de eerste assemblage.

## Montagevolgorde
1. Positioneer de connector met een montagemal.
   - J702A/B: monteer ze aan de onderzijde van de controller en houd ze haaks. Voorstel (nog niet beproefd): steek de controller op de TSW-pinnen
     terwijl je soldeert: dan werkt de vermogensprint zelf als mal.
2. Soldeer twee diagonaal tegenoverliggende pennen vast.
3. Controleer haaksheid en positie.
4. Soldeer de overige pennen afwisselend, om lokale warmteophoping te beperken.
5. Doe een visuele inspectie, een continuïteitsmeting en een controle op kortsluiting.
6. Voeg beide printen spanningsloos samen en controleer de mechanische passing. Bij 10 mm tussenruimte steekt de
   pin 3,46 mm in de socket (venster 2,62–4,06 mm, HW-016 §10).

Monteer de connectoren vóór de vermogensdraden van 2,5 mm².

Geeft de bout te weinig warmte af, gebruik dan een bredere beitelpunt in plaats van de temperatuur steeds te verhogen.

## Veiligheid
- Zet de afzuiging aan.
- Was na afloop je handen. Loodhoudend tin.
