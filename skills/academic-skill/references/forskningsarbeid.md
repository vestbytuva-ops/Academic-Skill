# Forskningsarbeid fra spørsmål til revisjon

Bruk dette for et forskningsprosjekt, en litteraturgjennomgang eller en fagfellelignende gjennomgang av et manus. Start på det trinnet brukeren trenger. Bruk [felles arbeidsgrunnlag](arbeidsgrunnlag.md) og [kildekontroll](kildekontroll.md) når det finnes kilder å kontrollere.

## Avgrens spørsmålet og søket

Skriv ett spørsmål som avgrenser fenomenet, konteksten og hva som kan besvares. Avklar hvilke kilder, målinger eller observasjoner som kan endre svaret. For en egen undersøkelse, skill planlagte analyser og utførte analyser i journalen. Dater endringer i spørsmål, utvalg eller analyse og noter hvorfor de ble gjort.

Bruk [dybdeundersøkelsen](deep-research.md) når du skal følge opp motstridende funn, sammenligne alternativer eller fortsette fra en tidligere forskningslogg. Bruk [søk og kildespor](research-search.md) for nettsøk, siteringssøk, motbelegg og kilder med felles opphav. Bruk [litteratursøk og utvalg](litteraturutvalg.md) for søkestrenger, utvalgskriterier og telling fra treff til studier. Et avgrenset eller ufullstendig søk skal beskrives med den dekningen det faktisk har.

## Spor belegg fra påstand til tekststed

Registrer versjonen du leste, forfatter og år når de er kjent, og DOI, nettadresse eller lokalt filnavn. Hvis et forhåndsmanus og en artikkel beskriver samme studie, noter forholdet i søkeloggen. Hold metadata, sammendrag, utdrag og fulltekst fra hverandre. Et nummerert funn eller et sitat får side, seksjon, tabell, figur eller radnummer fra det leste materialet.

Bruk [forskningsloggen](../assets/forskningslogg.json) når flere påstander må kontrolleres. `sources` registrerer kilder og faktisk tilgang. `claims` registrerer etterprøvbare utsagn og deres belegg. Sett `access` til `full-text`, `excerpt`, `abstract`, `metadata` eller `missing`. Hver kobling i `evidence` peker til en kilde-ID. Bruk `supports`, `limits`, `contradicts` eller `pending` i `assessment`. Bruk `location` til stedet du faktisk leste. Før endelig manus, sjekk referanser og litteraturliste begge veier og åpne de oppgitte stedene igjen.

Kjør [loggkontrollen](../scripts/sjekk_forskningslogg.py) med Python 3.10 eller nyere. Den sjekker at kildene og tekststedene er registrert og peker ut koblinger som må gjennomgås. Vurder selv om de registrerte stedene støtter påstanden. Uten Python kan du føre samme oversikt i en Markdown-tabell.

```sh
python scripts/sjekk_forskningslogg.py assets/forskningslogg.json
```

For en video, noter versjon, faktisk tilgang og tidsintervall. Bruk [videokilder og tekstspor](video-research.md) for å kontrollere et lokalt tekstspor uten å laste det opp.

Ved kontroll av ordlyd og tall kan du legge til `quote` på hvert belegg og oppgi lokale kildefiler med `--source`. Se [sitat- og tallkontrollen](kildebelegg.md) for fremgangsmåte og begrensninger.

## Skriv, gjennomgå og revider

Lag en disposisjon der hver del har en jobb i argumentet. Knytt hovedfunn til utført analyse eller lest kilde før du skriver tolkningen. Hold estimater, nevner, enhet, forbehold og alternativ forklaring nær funnet. Bruk [skriveveiledningen](skriving.md) og fagets eller tidsskriftets mal.

Les som en kritisk fagfelle i en egen gjennomgang. Prøv å finne den sterkeste alternative forklaringen og sjekk om metode og data støtter påstandens omfang. For hvert problem, oppgi sted i manuset, hva det gjør med konklusjonen og hvilken endring eller hvilket belegg som kan avklare det. Prioriter funn som påvirker gyldighet før språk. Gjennomgangen er et arbeidsinnspill til forfatteren.

Ved mottatte kommentarer, bruk [tilsvar til fagfeller](fagfellesvar.md) for punktvise svar og kontroll mot revidert manus. Ved revisjon, før en kort logg med innvending, beslutning og nytt tekststed. Hold faglige endringer synlige i et diff eller en separat revisjon når det passer. Marker hvilke spørsmål som fortsatt er åpne. Behold brukerens ansvar for metode, tolkning og eventuelle opplysninger om KI-bruk, og følg reglene som gjelder oppgaven eller publiseringsstedet. Avslutt med [sluttkontroll](sluttkontroll.md).
