# Faglige presentasjoner

Bruk denne veiledningen til konferanseinnlegg, seminar, oppgaveforsvar og faglige prosjektpresentasjoner. Velg problemstilling, målgruppe og taletid før du lager lysbilder. Bruk [presentasjonsveiledningen](presentasjoner.md) for talepunkter og [PowerPoint-design](powerpoint-design.md) for utforming og eventuell animasjon.

## Bygg et argument

Vis tidlig hvilket spørsmål publikum skal kunne svare på etter innlegget. Hva vet vi fra før, hva står uavklart, og hva legger dette arbeidet til? I et kort innlegg eller en orientering kan du gi svaret først og bruke resten av tiden på å vise grunnlaget. I et forsvar må utvalg, fremgangsmåte og viktigste begrensning være tydelige nok til at publikum kan vurdere slutningen.

Skriv én tittel per innholdsside som uttrykker hva publikum skal forstå, for eksempel «Tolv besøk ble registrert mandag» fremfor «Resultater». Les titlene i rekkefølge. Spør ved hver overgang om neste lysbilde svarer på, avgrenser eller følger av det forrige. Legg et resultats forbehold på samme lysbilde når det endrer hvordan tittelen skal tolkes.

## Vis belegget ved påstanden

- Bruk én figur, tabell eller illustrasjon per resultatlysbilde når det er nok til å vise påstanden. Fremhev det taleren omtaler med en leselig etikett, kontrast eller kort merknad.
- Oppgi enhet, grupper og relevant sammenligningsgrunnlag. Bruk diagram til mønstre og tabell når nøyaktige verdier er viktige. Gi figurtekst og aksetitler plass i projisert størrelse. Se [kildekontroll](kildekontroll.md) for å sjekke at omfang og tall samsvarer med materialet.
- Siter hvert lånt funn og hver lånte figur på lysbildet der de brukes. Gi figurens kilde og relevant sted under figuren. Samle fullstendige referanser etter konklusjonen eller i et eget notat når formatet krever det. Bruk [forskningsloggen](forskningsarbeid.md) dersom kildene allerede er registrert der.

Bruk [forskningsfigurer](forskningsfigurer.md) til å kontrollere måleskala, intervaller og bildetekst ved resultatformidling.

## Forbered framføring

Skriv detaljer og korte overganger i talernotatene. Lesbarheten på avstand avgjør hvor mye som får stå på lysbildet. Del heller opp et tett lysbilde før du reduserer skriften. Regn inn tid til skifte og avslutning. La konklusjonen svare på spørsmålet, og la den stå synlig når spørsmålsrunden starter. Legg detaljer om følsomhetsanalyser, alternative forklaringer og metodevalg i reservematerialet når det er nyttig.

Kjør gjennom presentasjonen i visningsstørrelse. Sjekk kontrast, rekkefølge, kildetekst, enheter og samsvar mellom figur og tittel. Hvis verktøyet gir tilgang til en redigerbar fil, kontroller at diagrammet og talernotatene følger med. Med teksttilgang kan du gi lysbildetitler, figurbeskrivelse, kilder og talepunkter i Markdown.

## Bygg PowerPoint lokalt

Fyll ut [lysbildemalen](../assets/fagpresentasjon.json) med titler, tekstpunkter, talernotater, eventuelle sekunder og kilder. Bruk `language` lik `nb` eller `en`. Registrer kildenes korte og fullstendige referanser under `sources`. Bruk kilde-ID-ene i `citations`. En valgfri `chart` blir et redigerbart stolpediagram med kategorier, tall, enhet og kilde med tekststed. Fyll `values` med par av kategorinavn og verdi. Byggeren setter kildereferansen under figuren og bruker bare siterte kilder i referanselisten.

Kjør [byggeren](../scripts/lag_fagpresentasjon.py) med Python 3.10 eller nyere og `python-pptx`. Bruk et nytt filnavn. Hvis Python mangler biblioteket, kan det installeres i et prosjektmiljø med `python -m pip install python-pptx`. Brukertitler og notater beholdes på innsendt språk.

```sh
python scripts/lag_fagpresentasjon.py assets/fagpresentasjon.json innlegg.pptx
```

Byggeren fordeler tekstpunkter over flere lysbilder når de tar mer plass enn tekstfeltet. Diagram og talernotater blir på det første lysbildet i delen. Sjekk antall lysbilder og lesbarheten før du planlegger overganger, animasjon eller taletid.

Se [PowerPoint-design og animasjon](powerpoint-design.md) for å legge til animasjon i den redigerbare filen når det er bestilt. Bruk tilgjengelige presentasjonsverktøy for en annen diagramtype, en tabell eller en påkrevd mal.
