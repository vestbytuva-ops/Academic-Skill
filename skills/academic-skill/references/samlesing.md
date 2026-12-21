# Sammenlign vurderinger fra to lesere

Bruk dette når to lesere vurderer de samme treffene eller fulltekstene. Avtal først [kriterier og utvalgslogg](litteraturutvalg.md), hvordan tvil skal håndteres og hvem som avgjør ved uenighet. Gi begge samme kildegrunnlag og hvert sitt tomme skjema. Behold de to vurderingene separat til begge er ferdige. To filer dokumenterer ikke i seg selv uavhengighet. Oppgi faktisk arbeidsmåte, også eventuell KI-bruk.

## Prøv med tre fiktive fulltekster

Bruk Python 3.10 eller nyere fra skillmappen. [Startloggen](../assets/samlesing/start.json) har tre fulltekster til vurdering. [Første leser](../assets/samlesing/forste.csv) og [andre leser](../assets/samlesing/andre.csv) har allerede gjort sine valg i øvelsen. Kjør kommandoene separat og velg nye filnavn i et privat arbeidsområde.

~~~sh
python -X utf8 scripts/sammenlign_vurderinger.py assets/samlesing/start.json --stage full_text --reviews assets/samlesing/forste.csv assets/samlesing/andre.csv --decision-sheet sammen.csv
~~~

Kommandoen gir kode 1. Les `review`, og åpne deretter det felles skjemaet. Skjemaet inneholder fritekst fra begge lesere.

| Rapport | Første vurderinger | Det leserne må avklare |
| --- | --- | --- |
| A1 | Begge inkluderer samme rapport og studie | Kontroller den forhåndsutfylte raden. |
| B2 | Begge utelater rapporten | «Feil målgruppe» og «Skoleelever» beskriver samme avvik i dette eksemplet. Velg én hovedgrunn ut fra kriteriene og dokumenter valget. |
| B3 | Én inkluderer, én mistenker dobbeltføring | Metodeavsnittet beskriver oppfølging av samme kurs. Knytt den nye rapporten til samme studie-ID som A1. |

Sammenlign utfyllingen med [det ferdige eksemplet](../assets/samlesing/vedtak.csv). Bruk dette eksemplet eller bytt siste CSV-sti til den ferdig vurderte kopien.

~~~sh
python -X utf8 scripts/sammenlign_vurderinger.py assets/samlesing/start.json --stage full_text --reviews assets/samlesing/forste.csv assets/samlesing/andre.csv --decisions assets/samlesing/vedtak.csv --output utvalg.json
python -X utf8 scripts/sjekk_litteraturutvalg.py utvalg.json --text nb
~~~

Den nye loggen har to inkluderte rapporter om én studie. De opprinnelige vurderingene er uendret. Bruk [litteraturmatrisen](litteraturmatrise.md) til å sammenligne de to tidspunktene.

## Lag egne skjemaer

~~~sh
python -X utf8 scripts/sammenlign_vurderinger.py utvalg.json --stage screen --template leser-a.csv
python -X utf8 scripts/sammenlign_vurderinger.py utvalg.json --stage screen --template leser-b.csv
~~~

Bruk en logg med åpne poster. `screen` henter bare `pending_screen`, mens `full_text` henter `pending_full_text`. Bytt til riktig trinn i alle kommandoene. Les sammendragene og fulltekstene i de opprinnelige kildene. Tabellen inneholder bare ID og tittel til identifikasjon.

1. Importer CSV som UTF-8 med tekstkolonner slik at ID-er som `001` bevares. Standard skilletegn er semikolon. Bruk `--delimiter comma` ved behov. Utvalgt tekst som kan tolkes som en formel, får en innledende apostrof. Behold radene og feltene `record_id`, `title`, `stage` og `version`. Sorter hele rader sammen.
2. Velg `include`, `exclude` eller `uncertain` i `decision`. Skriv en kort `reason` ved utelatelse eller tvil. Ved fulltekst krever en endelig beslutning også `location`. Ved inkludering av fulltekst må `study_ids` angi minst én studie, for eksempel `S1` eller `S1|S2` for to ulike studier. Ved første vurdering lar du de to siste feltene stå tomme.
3. Kjør [sammenligningen](../scripts/sammenlign_vurderinger.py) med `--reviews` og eventuelt `--decision-sheet`. Manglende svar eller utelatte rader må avklares før det felles skjemaet kan lages. Et uttrykkelig `uncertain` blir med til felles behandling.
4. Behold originalkolonnene i det felles skjemaet. Fyll ut de siste feltene og forklar uenighet, usikkerhet eller overstyring i `rationale`. Hvis en kilde, kriteriene eller et leservalg er endret, sammenlign på nytt. Versjonsfeltet kan avdekke endringer i loggen, men kontrollerer verken identiteten til leserne eller innholdet i en endret PDF.
5. Lag den nye loggen med `--decisions` og `--output` når alle radene er avklart. Første inkludering betyr at rapporten skal hentes. Registrer deretter hvem som hentet den og sett status til `pending_full_text` eller `not_retrieved` med grunn. Bevar originaler og avgjørelser som dokumentasjon.

Kode 0 betyr at den valgte operasjonen var vellykket. Ved oppdatering viser `remaining_checks` om det gjenstår arbeid i loggen. Kode 1 betyr at sammenligningen avdekket åpne saker. Se `decision_sheet_written` hvis du ba om et felles skjema. Kode 2 betyr feil i underlaget eller filbehandlingen.

## Tolk enigheten før avgjørelsen

For en oversikt over opprinnelige valg uten titler, ID-er eller begrunnelser kan du bruke `--text nb`, `--text nn` eller `--text en` sammen med `--reviews`. Kjør dette separat fra eksport av filer. Også små grupper og antall kan være gjenkjennelige.

~~~sh
python -X utf8 scripts/sammenlign_vurderinger.py assets/samlesing/start.json --stage full_text --reviews assets/samlesing/forste.csv assets/samlesing/andre.csv --text nb
~~~

`initial_agreement` teller bare par der begge valgte `include` eller `exclude`. Oppgi også hvor mange som manglet eller var usikre. Tabellen har første leser i radene og andre leser i kolonnene. Ulike grunner kan kreve avklaring selv når leserne har gjort samme valg.

I øvelsen er 2 av 3 valg like. Forventet enighet ut fra lesernes andeler er 4/9. Uvektet Cohens kappa er dermed `(2/3 − 4/9) / (1 − 4/9) = 0,40`. Ved ingen tellende par eller forventet enighet lik 1 står kappa som `null`. Tre par gir et tynt grunnlag for å vurdere praksis. Les uenighetene og sammenhold dem med kriteriene før du tolker tallet.
