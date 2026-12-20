# Fra henvisning til litteraturliste

Finn navnet på stilen, utgaven, språket og eventuelle lokale regler i oppgaven eller forfatterveiledningen. Bruk eksemplene der når de avviker fra standardstilen. Ved en uklar variant kan du vise et merket eksempel og si hva som må avklares før endelig formatering.

Sjekk først [henvisningene mot lista](referanseliste.md). Sammenlign deretter én henvisning og én full oppføring av hver kildetype med veiledningen. Vis brukeren hva som ble rettet og hvor det må følges opp. Ved spørsmål om støtte for en påstand må du også [lese kildestedet](kildebelegg.md).

## Velg stil

| Valg | Henvisning i et fiktivt manus | Kontroller særskilt |
| --- | --- | --- |
| `apa7` · APA 7 | (Solheim & Li, 2025) eller Solheim og Li (2025) | Ved direkte sitat, kontroller sidetall eller annen egnet plassering. Ved tre eller flere forfattere brukes normalt første etternavn og «et al.». Utvid ved fare for forveksling. |
| `harvard` · Cite Them Right Harvard | (Solheim and Li, 2025) på engelsk | Harvard finnes i flere varianter. Kontroller utgave, tegnsetting, forfatterliste og krav til lesedato mot institusjonens veiledning. |
| `ieee` · IEEE | Se resultatene [1]. | Nummerer i rekkefølge etter første henvisning. Bruk samme nummer neste gang. Flere kilder kan stå som [1], [2], [3]. Sjekk tidsskriftets forkortelse og plasseringen før punktum. |
| `vancouver` · NLM, citation-sequence | Se resultatene (1). | Følg tidsskriftets valg av parenteser eller annen nummerform. Kontroller forkortelser, sidetall og kilder som først forekommer i tabeller eller figurtekster. |

Forfatter og år kan være like for flere verk. Sjekk navn og dato før du tildeler bokstaver. Sammenhold sorteringen i lista med alle henvisninger i manuset. To henvisninger til samme verk beholder samme år og bokstav. Etter en flytting må du kontrollere nummereringen på nytt, også i noter og bildetekster.

**Harvard-utgave.** [Stilfilen](../assets/csl/harvard-cite-them-right.csl) oppgir 12. utgave i tittelen og 11. utgave i sammendraget. Krever oppgaven en bestemt utgave, sammenlign resultatet med eksempler fra den utgaven før du bekrefter samsvar.

## Prøv et lokalt eksempel

Kjør [referansekontrollen](../scripts/sjekk_referanser.py) fra skillmappen med Python 3.10 eller nyere. [Manuset](../assets/referansestil/manus.md) og [CSL-lista](../assets/referansestil/kilder.json) er fiktive, også DOI-en. Første kommando bruker bare Python. De neste trenger Pandoc med innebygd citeproc. Den siste krever også `python-docx` 1.2 eller nyere og et ledig filnavn.

~~~sh
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --style apa7
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style ieee --preview --language en
python -X utf8 scripts/sjekk_referanser.py assets/referansestil/kilder.json --markdown assets/referansestil/manus.md --style apa7 --bibliography-out referanser.docx
~~~

I manuset kommer artikkelen `follow` først og sist. Mellom disse henvisningene kommer bøkene `using` og `design` av samme forfatter.

- IEEE gir [1], [2], [3] og [1] i de fire posisjonene. Vancouver gir (1), (2), (3) og (1). Begge listene har tre oppføringer med artikkelen først.
- I APA 7 og den medfølgende Harvard-stilen sorteres *Designing a reading study* (2024a) foran *Using a glossary* (2024b). Derfor er den første bokhenvisningen i teksten (Berg, 2024b), selv om 2024a står først i lista.

## Bruk egne filer

- **Inndata.** Eksporter et relevant utvalg som CSL JSON. `--markdown` leser Pandoc-henvisninger som `[@follow, p. 14]`. Alternativt kan du bruke `--document manus.json` med Pandoc JSON fra før sitatbehandlingen. Sjekk manuelt om vanlige teksthenvisninger eller andre deler av dokumentet mangler i uttrekket.
- **Rekkefølge.** Se `sequence.basis`. Med manus følger kontrollen siteringsgruppene i metadata og deretter hovedblokkene. Uten manus viser `example_list_order` et eksempel basert på eksporten. Bruk manus før du godkjenner numre. Ved manglende eller dupliserte nøkler får du `unresolved` og må rette grunnlaget før eksport.
- **Felt.** `style_checks` viser hva som bør undersøkes per oppføring. `similar_citations` peker ut mulige sammenfall i forfatter og år. Sjekk hele forfatterlisten før du slår sammen oppføringer. Behold ukjente datoer, DOI-er og sidetall som uavklarte.
- **Forhåndsvisning.** `--preview` viser henvisningene og lista som tekst. Velg `--language nb` (standard), `nn`, `en` eller `en-GB`. Språket styrer blant annet bindeord og datoer. Kontroller direkte sitater mot originalen. Vancouver-stilen kan utelate en sideangivelse som følger nøkkelen.
- **Word.** `--bibliography-out` gir en egen fil med redigerbare avsnitt, hengende innrykk og samme oppføringer som forhåndsvisningen. Den lager ingen dynamiske Zotero-felt. Sjekk `bibliography_written`, åpne filen og kontroller skrift, kursiv, lenker og linjeskift. Bevar eksisterende kildefelt i [Word-manuset](office-filer.md).
- **Resultat.** Les alltid `review`. Kode 0 betyr ingen utslag i de valgte kontrollene. Kode 1 betyr at noe må undersøkes. Det kan fortsatt være skrevet en Word-fil. Kode 2 betyr feil i inndata, avhengigheter eller behandling. Kontroller kildens identitet og innhold separat.

Skriptet gjør ingen nettoppslag. Nøkler kan inneholde personopplysninger. Forhåndsvisning og eksport kan også vise navn, titler, lenker og tekst knyttet til henvisninger. Del bare det som trengs. [Citation Style Language](https://citationstyles.org/) leverer de fire stilfilene under [CC BY-SA 3.0](../assets/csl/ATTRIBUTION.md).
