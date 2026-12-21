# Referanseliste og henvisninger

Bruk dette når brukeren vil avstemme henvisninger mot litteraturlista eller finne mulige dubletter. Les [referansestiler](referansestiler.md) for APA 7, Harvard, IEEE, Vancouver og redigerbar Word-liste. Ved en påstand om hva en kilde sier, les også [kildekontroll](kildekontroll.md).

## Sjekk begge veier

1. Avklar hvilken fil som er manuset og hvilken liste som hører til. Bruk kravene til stil og utgave som gjelder i oppgaven. Et helt Zotero-bibliotek kan inneholde mange kilder som med hensikt er utelatt fra manuset.
2. Finn henvisningene i tekst, noter, figurtekster, tabeller og vedlegg som er med i kontrollen. Del en gruppehenvisning i enkeltkilder. Noter plasseringen og koble hver kilde til en oppføring ved hjelp av nøkkel eller relevante bibliografiske felt. Sjekk forvekslinger mellom utgaver og arbeider av samme forfatter samme år.
3. Gå motsatt vei. Merk manglende oppføringer, flertydige nøkler, mulige dubletter og oppføringer uten henvisning hver for seg. Skill en referanseliste fra en bredere bibliografi med bakgrunnslesing. Bekreft dubletter mot originalen før du foreslår sammenslåing. Vis hvor eventuelle nøkkelendringer må føres videre.
4. Sjekk så formatering, rekkefølge og tegnsetting mot den valgte veiledningen. Behold felter som virker uvanlige til de er avklart. Manglende DOI, dato eller sidetall skal ikke fylles med gjetninger. Se [engelsk akademisk skriving](english.md) ved engelskspråklig leveranse.
5. Vis hva du leste, hva du kontrollerte ved oppslag og hva som er uavklart. Et treff på nøkkelen viser bare en kobling. For å bekrefte kilden trengs en kontroll av identitet og utgave. For å bekrefte påstanden trengs et lest kildested.

**Eksempel.** Manuset bruker `A1` og `B3`. Lista har `A1`, `b3` og `C4`. Undersøk om `B3` og `b3` er samme verk før du retter noe. Sjekk om `C4` er avtalt bakgrunnslesing. Behold originalen under gjennomgangen.

Vil brukeren sammenligne tittel, forfattere og år med registerdata eller finne meldinger om rettelser og tilbaketrekking, følg [DOI-kontroll](doi-kontroll.md). Start med lokale data. Eksterne oppslag må være bestilt.

## Lokal kontroll av strukturerte data

Bruk [referansekontrollen](../scripts/sjekk_referanser.py) med Python 3.10 eller nyere. Eksporter utvalget som CSL JSON, for eksempel fra Zotero. Listen må ha feltet `id` for hver oppføring. Bruk samme nøkkelsystem i manus og eksport. Tall-ID-er fra ett bibliotek passer ikke nødvendigvis med BibTeX-nøklene i en annen eksport.

~~~sh
python -X utf8 scripts/sjekk_referanser.py kilder.json
python -X utf8 scripts/sjekk_referanser.py kilder.json --document manus.json
~~~

Første kommando peker ut gjentatte ID-er og mulige DOI-dubletter etter en enkel normalisering. Nummereringen i `review` starter på 1 i eksporten. Andre kommando sammenholder også nøklene med `Cite`-elementer i Pandoc JSON før behandling med `--citeproc`. Du kan lage de to inndatafilene fra en lokal kopi av [LaTeX-eksemplet](latex-manuskript.md). Kjør fra prosjektmappen med alle delfilene og velg ledige utfilnavn. Bruk bare prosjekter du kan behandle lokalt.

~~~sh
pandoc --from=bibtex --to=csljson --fail-if-warnings kilder.bib -o kilder.json
pandoc --from=latex --to=json --fail-if-warnings manuskript.tex -o manus.json
~~~

Et Markdown-manus kan du gi direkte til skriptet med `--markdown manus.md` når Pandoc er tilgjengelig. Gi skriptet filstiene fra der du kjører det. LaTeX-eksemplet skal gi én henvisning til `lesesal2026`. Når referansene er innebygd i dokumentets metadata, samle dem i CSL-lista og bruk en arbeidskopi uten de innebygde oppføringene.

- `missing` viser manglende nøkler med plassering i metadata eller nummerert hovedblokk i dokumentet. Blokknummeret er ikke et sidetall.
- `unused` viser oppføringer som verken er sitert eller uttrykkelig tatt med via `nocite`. `@*` i `nocite` tar med hele lista. `citation_count` teller hver enkelt nøkkel i en gruppehenvisning.
- Kode 0 betyr at skriptet ikke fant avvik i kontrollen som ble kjørt. Kode 1 viser punkter til gjennomgang og 2 betyr ugyldige eller uleselige inndata. Skriptet gjør ingen eksterne oppslag eller endringer i filene.

Kontroller at henvisningene faktisk kom med ved konvertering. Stikkprøv særlig egendefinerte makroer, noter og figurtekster. Manuelt skrevet «(Hansen, 2024)», en skannet PDF eller ferdig formatert tekst kan mangle maskinlesbare henvisninger. Bruk da den manuelle kontrollen ovenfor, også når Pandoc eller Python mangler.
