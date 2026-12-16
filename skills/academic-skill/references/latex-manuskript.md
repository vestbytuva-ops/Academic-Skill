# LaTeX-manuskript og lokal kompilering

Bruk denne arbeidsflyten for artikler, rapporter, avhandlinger og andre faglige LaTeX-prosjekter. Bruk [forskningsarbeid](forskningsarbeid.md) for problemstilling, belegg og faglig revisjon. Følg dokumentklassen og byggemetoden brukeren eller tidsskriftet har valgt.

## Jobb i kildene

Identifiser rotfilen som inneholder `\documentclass`, og finn filene den inkluderer. Behold navn, mappestruktur, sitatnøkler og figurstier i et eksisterende prosjekt. Bruk `\label` og `\ref` for figurer, tabeller og ligninger. Sjekk at `\cite` viser til riktig utgave av arbeidet. Behandle en `.bib`-oppføring som bibliografiske metadata og bruk det leste materialet til å vurdere påstander.

For et nytt manus uten oppgitt mal, kopier [hovedfilen](../assets/latex/manuskript.tex), [resultatdelen](../assets/latex/resultater.tex) og [bibliografien](../assets/latex/kilder.bib) til samme prosjektmappe. Eksemplet viser en flerdelt fil med tabellreferanse, sitatnøkkel og bibliografi. Bytt ut øvingsmaterialet med brukerens eget materiale.

Se over endringsforslaget i `git diff --` med de berørte filene hvis prosjektet allerede bruker Git. Gjør en endring som er avgrenset til bestillingen, og forklar hvilke deler i manuset den endrer. Kjør analyse i prosjektets eksisterende miljø når data og tillatelser finnes. Registrer datagrunnlag, kommando og filen som tabellen eller figuren bruker.

For å avstemme nøklene i et manus og en BibTeX-fil før bygg, se [referanseliste og henvisninger](referanseliste.md).

## Bygg og kontroller

[Byggeren](../scripts/bygg_latex.py) trenger Python 3.10 eller nyere og en lokal LaTeX-motor. Den prøver Tectonic med lokalt bufrede pakker og deretter Latexmk med pdfLaTeX, dersom de er installert. Bruk `--engine` for å velge én motor. Bruk `--allow-downloads` når Tectonic kan hente manglende pakker. Bruk prosjektets vanlige kommando dersom malen trenger for eksempel LuaLaTeX eller en tilpasset byggeregel.

~~~sh
python scripts/bygg_latex.py artikkel/manuskript.tex artikkel/utkast.pdf
~~~

Kjør bygg mot kildefiler du kan bruke lokalt. Skriptet slår av shell escape og hopper over Latexmk-konfigurasjonsfiler. Tectonic kjøres med `--untrusted`. Bruk et eget prosjektmiljø for materiale som krever særskilt isolasjon.

Åpne PDF-en etter bygg. Se etter uavklarte referanser, bibliografi, avkuttede tabeller, matematikk og norske tegn. Rett årsaken i kilden og bygg igjen til et nytt filnavn. Hvis lokal motor, pakker eller mal mangler, lever kildefilene med en konkret forklaring på hva som mangler for å fullføre bygget. Se [PDF og utskrift](pdf-og-utskrift.md) for siste sidekontroll.
