# Kvantitativ analyse

Bruk denne veiledningen for tall fra undersøkelser, forsøk og observasjoner. Ta utgangspunkt i spørsmålet og hva én rad betyr. Bruk [datarapporter](datarapporter.md) for ferdige tabeller i Office og [forskningsfigurer](forskningsfigurer.md) for å vise estimater med intervaller.

## Før du regner

- Definer størrelsen du vil si noe om, hvilken gruppe den gjelder og måleenheten. Skriv retningen på en forskjell, for eksempel «etter minus før» i poeng. Merk hva som var planlagt og hva som ble undersøkt etter at du så dataene.
- Sjekk hvor mange uavhengige enheter du har. Flere svar fra én elev, elever i samme klasse eller to målinger av samme person kan henge sammen. Kontroller nøkler, måletidspunkt og koblinger før du teller. Behold opprinnelige data.
- Les kodeboken. Tell manglende verdier og skill dem fra null, «vet ikke» og «ikke relevant». Vis nevner og hvor mange som faller bort ved hvert utvalg. Sammenlign grupper eller tidspunkt for å se om frafallet kan påvirke tolkningen.
- Undersøk enheter, mulige tastefeil, fordeling og avvikende observasjoner. Sammenlign med originalen ved mistanke om feil. Begrunn utelatelser og vis hvor følsomt resultatet er for dem. Bruk bare avidentifiserte data som trengs for oppgaven, og vurder om små grupper kan gjenkjennes.

## Velg mål og metode

| Spørsmål | Første beregning | Hva kan endre analysen? |
| --- | --- | --- |
| Hvor mange valgte A? | Antall og andel med oppgitt nevner. Vis ubesvarte for seg. | Flervalg, utvalgsvekter og hvem som faktisk fikk spørsmålet. |
| Hva er en typisk verdi? | Vis fordelingen. Bruk for eksempel median og kvartiler ved skjevhet, gjennomsnitt og standardavvik ved spørsmål om gjennomsnitt. | Ekstremverdier, skalanivå og mange svar på laveste eller høyeste mulige verdi. |
| Hvordan skiller to grupper seg? | Beskriv begge gruppene og beregn en konkret forskjell i opprinnelig enhet. | Uavhengighet, ulik spredning, klynger, hvordan gruppene ble valgt og mulige bakenforliggende forhold. |
| Hvordan endret de samme personene seg? | Beregn endringen per komplett par og oppsummer endringene. Vis antall gyldige målinger ved hvert tidspunkt i tillegg. | Feilkoblinger, frafall og fordelingen av endringene. |
| Hvordan henger to størrelser sammen? | Vis et spredningsdiagram eller en krysstabell og undersøk mønsteret. | Ikke-lineær sammenheng, gjentatte målinger, påvirkningsrike punkter og mulige tredjevariabler. |

Velg en eventuell test eller modell etter design, målenivå og spørsmålet som skal besvares. Welchs t-test kan være aktuell når du sammenligner gjennomsnittet i to uavhengige grupper. For par er det differansene som analyseres i en paret t-test. Begrunn om tilnærmingen passer utvalget og fordelingen. En normalitetstest alene avgjør ikke metodevalget. Ved mange sammenligninger, oppgi hvilke som var planlagt og hvordan du håndterer risikoen for tilfeldige utslag.

## Fra beregning til påstand

Rapporter antall, estimat, enhet og retning. Ved statistisk slutning, angi usikkerhet med metode og nivå, antakelser og eventuelt teststørrelse, frihetsgrader og p-verdi. Forklar den praktiske betydningen. Hvis intervallet for en differanse rommer både null og en vesentlig forskjell, kan du ikke konkludere med at effekten er fraværende. Skill prosentpoeng fra relativ endring. Fra 20 % til 25 % er fem prosentpoeng eller 25 % relativ økning.

Kontroller minst ett tall mot rågrunnlaget og bruk samme utvalg i tekst, tabell og figur når de beskriver samme resultat. Oppgi hvilke analyser som faktisk er kjørt. Ved manglende data eller verktøy, lever det som kan regnes ut og en presis plan for resten. Bruk [kildekontroll](kildekontroll.md) ved vurdering av årsakspåstander og [forskningsarbeid](forskningsarbeid.md) for å dokumentere avvik fra planen.

## Oppsummer en CSV lokalt

[Analyseverktøyet](../scripts/beskriv_data.py) trenger Python 3.10 eller nyere. Det leser bare den valgte UTF-8-filen og skriver JSON til skjermen. [Øvingsdataene](../assets/maalinger.csv) har én rad per enhet. Kolonnene `før` og `etter` er fiktive poengsummer.

~~~sh
python -X utf8 scripts/beskriv_data.py assets/maalinger.csv --delimiter semicolon --decimal , --columns før etter
python -X utf8 scripts/beskriv_data.py assets/maalinger.csv --delimiter semicolon --decimal , --id enhet --paired før etter
~~~

I første kjøring er gjennomsnittene 4 og 3 poeng. Utvalgene er ulike selv om begge har fem svar. I den andre kjøringen har fire enheter begge målingene. Endringene er +1, 0, +2 og −1 poeng. Gjennomsnittet av endringene i `pairs.after_minus_before` er +0,5 poeng. Én enhet har bare førmåling og én har bare ettermåling. Uten Python kan du føre den samme kontrollen i en tabell med én differanse per komplett par.

- Standardformatet bruker komma mellom kolonnene og punktum i desimaltall. Velg `--delimiter tab` ved tabulator. Utelat tusenskilletegn og bruk høyst 15 signifikante sifre for tall som skal gjengis i JSON. Ved behov for høyere presisjon, behold originalmålingene og bruk et egnet analyseverktøy. Kontroller formatet mot en kjent verdi før du tolker resultatene.
- Tomme felt regnes som manglende. Oppgi andre koder eksplisitt, for eksempel `--missing NA --missing -99` når kodeboken sier det. En rad uten tegn hoppes over. En rad med tomme felt og skilletegn teller med.
- `--id` sjekker at hver rad har en unik ID. `--paired` krever dette og to målekolonner i riktig rekkefølge. Kontroller selv at målingene tilhører samme enhet. Data med én rad per tidspunkt må først kobles med en kontrollert nøkkel.
- Legg til `--by gruppe` for separate oppsummeringer. Grupper uten etikett vises under `null`. Bruk bare gruppenavn som kan vises. ID-kolonnen skrives ikke ut. Vurder delingsrisiko også ved aggregerte tall.
- `n` og `missing` teller observerte og manglende verdier. Kvartilene bruker lineær interpolasjon med endepunktene inkludert. Utvalgsstandardavviket `sample_sd` bruker nevneren n − 1 i variansen. Ved færre enn to observasjoner er kvartiler og standardavvik `null`. Ved null observasjoner er alle beregnede mål `null`.

Skriptet gir beskrivende mål. Det utfører ingen hypotesetest. Ved kode 2, undersøk melding og radnummer og avklar format eller datagrunnlag før ny kjøring.
