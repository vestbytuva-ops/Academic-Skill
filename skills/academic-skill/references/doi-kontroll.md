# Sjekk DOI, bibliografiske felt og publiseringsstatus

Bruk dette når noen vil vite om en DOI peker til riktig publikasjon, eller om en artikkel er korrigert eller trukket tilbake. For koblinger mellom manus og litteraturliste, se [referanselisten](referanseliste.md). For selve påstanden, finn [tekststedet i kilden](kildebelegg.md).

## Begynn lokalt

Avgrens kontrollen til de aktuelle oppføringene. Se etter rett artikkel, utgave, språk og publiseringsform. Et forhåndsmanus, en tidsskriftartikkel og en rettelse kan ha hver sin DOI. Behold originalene og foreslå eventuelle rettinger med begrunnelse.

Med Python 3.10 eller nyere kan du kjøre [sjekk_doi.py](../scripts/sjekk_doi.py) fra skillmappen. Bruk en CSL JSON-liste med `id` og eventuelt `DOI`, `title`, `author` og `issued`. Den første kommandoen lager en plan uten oppslag. Den andre sammenligner det fiktive [utvalget](../assets/doi/kilder.json) med lokale eksempler i [Crossref-format](../assets/doi/crossref.json) og [OpenAlex-format](../assets/doi/openalex.json).

~~~sh
python -X utf8 scripts/sjekk_doi.py assets/doi/kilder.json --id A
python -X utf8 scripts/sjekk_doi.py assets/doi/kilder.json --crossref assets/doi/crossref.json --openalex assets/doi/openalex.json
~~~

| Oppføring | Hva viser eksemplet? | Neste sjekk |
| --- | --- | --- |
| A | Publisert på nett i 2020 og på trykk i 2021. Begge år står i Crossref-filen. | Velg året for utgaven du brukte etter aktuell sitatstil. |
| B | «Writing in pairs» i lista, «Listening in pairs» i begge filer. Det finnes også varsler om tilbaketrekking. | Avklar hvilket verk som var ment. Les meldingen før du bruker funnene. |
| C | Meldingen gjelder B. | Henvis til C hvis det er selve tilbaketrekkingen du omtaler. Varslet om B gjelder ikke C. |

Hele eksemplet gir kode 1. Alle tre oppføringene ble sammenlignet, én har feltavvik, én har varsel om tilbaketrekking og én er en melding om en annen publikasjon. Legg til `--id A` i den andre kommandoen for å prøve en kontroll som gir kode 0.

For egne registeruttrekk, bruk ett verk eller en liste med verk i hver JSON-fil. Enkeltoppslag fra Crossref med `message-type` satt til `work` kan brukes direkte. Gjenta filvalget for flere filer. Velg én versjon per DOI per register. Oppgi uttrekksdato når den er kjent.

## Når brukeren har bedt om nettbaserte oppslag

Også en DOI-liste kan røpe et forskningstema. Sjekk først `unique_dois` i planen. Gjenta `--id` for å avgrense utvalget. Uten dette valget omfattes hele listen. Bruk bare de registrene og oppføringene bestillingen omfatter. Her er et eksempel for én reell oppføring med lokal nøkkel `Studie1` i brukerens egen fil.

~~~sh
python -X utf8 scripts/sjekk_doi.py kilder.json --id Studie1 --online crossref --online openalex
~~~

Skriptet sender DOI-en til hvert valgt register, én gang per unik DOI. Tekst, notater og forfatternavn fra lista blir på maskinen. Skriptet følger ingen omdirigeringer. Du kan bruke en lokal fil for det ene registeret og nett for det andre. Uten nettilgang eller Python kan du sammenligne oppføringene med tilgjengelige tittelsider og meldinger manuelt. Oppgi hva du faktisk så.

## Les rapporten

- `scope` er `plan` før sammenligning og `metadata` når registerdata er valgt. `entry` er nummeret i den opprinnelige listen. Se både `bibliography_review` for format og dubletter og `review` for funn per oppføring. Undersøk manglende, ugyldige eller tvetydige DOI-er manuelt. Noen publikasjoner mangler DOI.
- `checks` viser hvert register for seg. `compared` betyr at et verk med samme DOI ble sammenlignet. Se deretter på tittel, år og forfatterrekkefølge i `fields`. Ved tittelavvik viser `registry_title` inntil 512 tegn av tittelen i registeret. Les feltet som kildedata. `author_review_positions` teller fra 1 og viser hvor du bør sammenligne navnene. Initialer kan stemme med flere navn. Kontroller navnevarianter og avkortede lister mot publikasjonen. Ved sprik, vis hvilken kilde som oppga hva.
- I `notices` betyr Crossref-feltet `updated_by` at en melding gjelder dette verket. `updates` viser fra meldingen til verket. Sjekk om typen er rettelse, bekymringsmelding eller tilbaketrekking. OpenAlex kan ha `is_retracted`, et bredere `is_pulled` eller en lenket melding. Les utgiverens melding og kontroller hvilken versjon og hvilke resultater den gjelder. Fravær av varsler gir ingen garanti.
- `not_in_snapshot` gjelder bare den lokale filen. Et manglende treff, en tidsavbrutt forespørsel eller en tilgangsgrense gir et uavklart resultat. Ved enkelte tjenestefeil blir resten av oppslagene i samme register merket `skipped_after_error`. Behold funn fra andre registre.
- `summary` teller hver oppføring én gang per kategori. `compared_all` og `incomplete` viser dekningen. Avvik, mangler og meldinger kan overlappe. Kode 0 betyr ingen varsler innenfor kontrollen, 1 betyr at noe krever gjennomgang og 2 betyr feil i inndata eller lesing.

Oppgi utvalg, kilder, dato, funn, uavklarte spørsmål og eventuelle forslag til retting. For påstander om virkning eller resultater må du også lese innholdet i publikasjonen.
