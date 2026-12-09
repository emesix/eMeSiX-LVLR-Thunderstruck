# Register corrigerende acties

Alle reviewbevindingen met hun opvolging. Status: **open**, **in uitvoering**, **gesloten** (met bewijs).

## Gebruikersreviews tot nu toe

| CA | Bron | Bevinding | Actie | Status / bewijs |
|---|---|---|---|---|
| CA-01 | review 09-12 | "geen synchronisatie tussen cellen" was onjuist; meetbalans vraagt gelijktijdige samples | sync-eis + opties | gesloten: TS-MEAS-05, ADR-0003 (methode nog open, O-04) |
| CA-02 | review 09-12 | V_DS-pad: ADC-resolutie onvoldoende voor nauwkeurige RDS(on) | grof/fijn gesplitst, fijn optioneel | gesloten: TS-DIAG-02/03, `test_coarse_vds…`, `test_fine_vds…` |
| CA-03 | review 09-12 | topologiedetectie door cellen één voor één in te schakelen is niet sluitend | SP-enumeratie, ononderscheidbare klassen | gesloten: ADR-0005, `test_topology.py` |
| CA-04 | review 09-12 | 5–10 µs is geen overlevingsgarantie; bypass niet af te schakelen door de cel | volledige keten + centrale beveiliging | gesloten: ADR-0004, `test_latency…`, TS-PROT-08 |
| CA-05 | review 09-12 | 826 A is geen worstcase (warme RDS(on) gebruikt) | koude minimale padweerstand, externe bypass | gesloten: `test_worst_case…`, `test_external_bypass…` |
| CA-06 | review 09-12 | fijn V_DS-pad: resolutie ≠ nauwkeurigheid | optioneel / DNP | gesloten: ADR-0007 §8 |
| CA-07 | review 09-12 | ADR-0001 ging uit van externe weerstanden + bouten | LC200-module | gesloten: ADR-0007 |
| CA-08 | review 09-12 | 5 V-hulpbus schaalt niet | 5 V vervalt; 12/24 V vergelijken | in uitvoering: `test_5v…`, `test_24v…`; prijs in componentselectie |
| CA-09 | review 09-12 | positie-token onnodig complex | serienummers bij provisioning | gesloten: ADR-0008, `test_identity.py` |

## CDR-001, bevindingen F-01 t/m F-13

**Open: het brondocument CDR-001 staat niet in de repository en ook niet in Downloads.** Het is dus niet bekend
welke bevindingen F-01…F-13 omvat. Ze worden hier pas overgenomen als het document beschikbaar is, met
een verwijzing naar de tekst. Ze worden niet gereconstrueerd. Daarna volgt per bevinding een koppeling aan
een bestaande CA (als die al verwerkt is) of een nieuwe CA.

| CA | CDR-001 | Bevinding | Actie | Status |
|---|---|---|---|---|
| — | F-01 … F-13 | *(wacht op brondocument)* | — | open (O-17) |
