# Sluttkontroll

1. Sammenhold leveransen med oppgaveteksten, kriteriene og brukerens bestilling. Prioriter avvik som kan endre svaret, resultatet eller vurderingen.
2. Ved revisjon, sammenlign originalen og den reviderte teksten. Kontroller hvem som gjør hva, tid, omfang, negasjoner, usikkerhet, tall med enhet, sitater og tilknyttede kildehenvisninger. Sjekk betydningen også når ordlyden er lik.
3. Sjekk at tekst, tabeller og presentasjon viser samme funn. Merk hvilke opplysninger som trenger kilde eller materiale du mangler.
4. Gi sted, betydning og ett neste grep for hvert viktig avvik. Rett det du har grunnlag for når brukeren ba om ferdig revisjon. Begrunn faglige rettelser.

## Sjekk innleveringen mot kravene

Når brukeren spør om oppgaven er klar, les oppgaveteksten og vurderingskriteriene sammen med den faktiske leveransen. Bruk [oppgaveforståelse](oppgaveforstaelse.md) for å tolke krav og [norsk skole](norsk-skole.md) ved spørsmål om norsk læreplan i en norskspråklig skoleoppgave.

1. Oppgi hvilke deler du har kunnet lese. Skill obligatoriske krav, betingede krav og egne forbedringsforslag. Del sammensatte krav i deler som kan kontrolleres hver for seg. Bruk oppgitt vekting når den finnes.
2. Knytt hvert krav til et konkret sted og en kort vurdering. En overskrift om drøfting viser hvor du skal lete. Se etter om resonnementet faktisk veier argumenter mot hverandre.
3. Skill mellom «oppfylt», «delvis oppfylt», «mangler» og «kan ikke kontrolleres». Bruk «mangler» bare når du har sett hele den relevante delen. Si fra om to krav strider mot hverandre. Oppgi hvilke kontroller du utførte, for eksempel å gjenta et regnestykke eller kjøre en test.
4. Prioriter rettelser som endrer konklusjonen eller oppfyller et uttrykkelig krav. Etter retting, kontroller de berørte delene igjen. Ved bestilling om bare å sjekke, behold utkastet urørt.

**Eksempel med et utdrag.** Læreren krever en sammenligning av to tekster med ett sitat fra hver og en litteraturliste. Brukeren har bare delt avsnitt 2.

| Krav | Belegg i avsnitt 2 | Vurdering og neste grep |
| --- | --- | --- |
| Sammenlign | Viser hvordan begge fortellere skjuler informasjon | Oppfylt i avsnittet dersom sammenhengen forklares |
| Siter begge | Sitat fra A og parafrase av B | Delvis oppfylt her. Se etter et relevant sitat i B. |
| Litteraturliste | Slutten av oppgaven er ikke delt | Kan ikke kontrolleres fra utdraget |

Ved en ferdig fil kan du bruke [lokal innleveringskontroll](innleveringskontroll.md) for ordgrenser, seksjoner, figurhenvisninger, vurderingskriterier og spor i Word og PDF. Kontroller funnene i originalen før du foreslår rettelser.

## Før innsending av et forskningsmanus

Bruk bare relevante krav fra tidsskriftet eller konferansen. Sammenhold sammendrag, metode, resultat, [figurer](forskningsfigurer.md), tabeller og konklusjon. Følg ett sentralt tall fra datagrunnlag til siste omtale. Sjekk om ulike nevnere skyldes utvalg, frafall eller en feil. Kontroller også definisjoner, forkortelser, nummerering, krysshenvisninger og [referanseliste](referanseliste.md).

Ved krav om anonym vurdering, undersøk filnavn, forfatterfelt, takksigelser, lenker, kommentarer og dokumentegenskaper så langt tilgangen rekker. Behold originalfilene. Marker manglende opplysninger om finansiering, samtykke, interessekonflikter, forfatterbidrag, datatilgang og KI-bruk når de kreves. Be forfatteren bekrefte faktiske forhold før du formulerer erklæringer.

## Tell ordrette uttrykk

Bruk `scripts/sjekk_uttrykk.py` når du har tilgang til begge autoriserte tekstversjoner i UTF-8, brukeren vil bevare konkrete uttrykk, og det er nyttig å sammenligne antallet. Velg ordrette strenger fra originalen. Ta med sitatets kilde, fortegn, eksponent eller enhet når den hører sammen med uttrykket. Legg strengene i en JSON-liste, for eksempel `["12 av 18", "«litt lettere» (Vedlegg A, s. 2)"]`.

I Claude.ai kan opplastede originaler og uttrykkslister ligge i `/mnt/user-data/uploads/`, og en bestilt revisjon du har laget kan ligge i `/mnt/user-data/outputs/`. Bruk de faktiske stiene. Hold private filer utenfor skillmappen. Legg bare revidert tekst i revisjonsfilen, uten endringslogg. Lag eventuell midlertidig uttrykksliste utenfor både skillmappen og utmappen. I lokale agenter, bruk lokale filstier.

Kjør fra skillmappen med stiene til de tre filene.

```sh
python3 scripts/sjekk_uttrykk.py \
  /mnt/user-data/uploads/original.txt \
  /mnt/user-data/outputs/revisjon.txt \
  /mnt/user-data/uploads/uttrykk.json
```

| Avslutningskode | Utskrift og betydning |
| --- | --- |
| 0 | `BESTÅTT` betyr likt antall for alle valgte uttrykk. |
| 1 | `FEIL indeks=0 antall_original=2 antall_revisjon=1` viser et eksempel på avvik. Indeksen teller fra null i JSON-listen. |
| 2 | `FEIL` betyr ugyldig grunnlag. Ved enkelte feil følger indeks, for eksempel `FEIL indeks=0 antall_original=0` når uttrykket mangler i originalen. |

Like antall sier bare noe om de valgte uttrykkene. Les sitatet sammen med påstanden og kilden for å oppdage flytting, kontekstbytte eller endret mening. Kontroller plasseringen av en henvisning selv om sitatet har uendret antall forekomster.

## Sammenlign manuelt ved manglende kodekjøring

Hvis kodekjøring eller Python mangler, si at du sammenligner uttrykkene manuelt. Bruk de tilgjengelige tekstversjonene og tell de samme bokstavelige tegnrekkene, også overlappende treff. Bevar mellomrom, tegn, store og små bokstaver og linjeskift så langt de er synlige. Ved siffer i begynnelsen eller slutten, se om tilstøtende sifre eller et desimalskilletegn mellom sifre gjør treffet til del av et større tall. «9 mg» er et annet uttrykk enn «19 mg» eller «2,9 mg», og «2,9 mg» skiller seg fra «29 mg».

Oppgi hvilke uttrykk som mangler i originalen og hvilke som har endret antall. Oppgi kontrollens avgrensning når en tekst, et tegn eller et linjeskift ikke kan leses sikkert. Vurder meningen i sammenheng også ved manuell kontroll.
