# Litteratursøk og utvalg

Start med det brukeren trenger. Ved et søkeforslag leverer du søkestrenger og en måte å prøve dem på. Har brukeren valgt artiklene selv, avgrenser du gjennomgangen til disse. Bruk [kildekontroll](kildekontroll.md) for enkeltpåstander og [forskningsarbeid](forskningsarbeid.md) for manuset og koblingen til forskningsloggen.

## Fra spørsmål til søk

1. Skriv ned hvem eller hva spørsmålet gjelder, konteksten og hva en studie må ha undersøkt for å gi svar. Fastsett inklusjonskriterier, grunner for utelatelse og hvordan grensetilfeller skal avgjøres. Dater endringer og vurder berørte treff på nytt.
2. Lag ett sett med synonymer per begrep. Kombiner synonymer med `OR` og begreper med `AND`. Tilpass emneord, søkefelt, fraser og trunkering til hver database. Prøv en bredere variant hvis et utfall eller filter kan skjule relevante treff.
3. Skill et forslag fra et utført søk. For hvert faktisk søk registrerer du database og plattform, dato, nøyaktig streng, filtre, antall treff og eksporterte poster. Et planlagt søk har ukjent antall treff. Ved oppdatering beholder du tidligere søk og registrerer den nye eksporten for seg.
4. Kontroller om kjente relevante arbeider finnes i eksporten når du har slike eksempler. Sjekk om deler av resultatlista er eksportert to ganger eller mangler. Når du finner nye artikler via referanser eller siteringer, registrer hvilken artikkel du startet med.

**Eksempel på et uprøvd søk.** For spørsmålet om hvordan studenter bruker ordlister i fagtekster, prøv `("word list" OR glossary OR ordliste) AND (student OR undergraduate)`. Sjekk om flertallsformer og lokale faguttrykk gir andre treff. Hvis du også krever ordet «læringsutbytte», kan du gå glipp av studier om bruk alene.

## Følg treffet til riktig studie

Når to lesere vurderer samme materiale, bruk [separate skjemaer og felles avgjørelser](samlesing.md). Oppgi hvilke trinn som faktisk hadde to lesere.

- Gi hver eksporterte post en stabil ID og behold kilde og originalpost. Kontroller mulige dubletter mot identifikator, tittel, forfattere, år og utgave. Koble en bekreftet dublett til den beholdte posten. Lik tittel alene er utilstrekkelig.
- Vurder tittel og sammendrag mot kriteriene. Ved tvil går treffet videre til fulltekst eller står åpent. Skill en rapport du ennå leter etter fra en du har forsøkt å hente uten å lykkes.
- For hver fulltekst som utelates, noter én primær grunn og hvor den framgår. Ved uenighet, vis vurderingene og hva som avgjør saken. Oppgi hvem som faktisk vurderte materialet. To gjennomlesinger med samme agent teller ikke som uavhengig dobbeltvurdering.
- Bruk felles studie-ID for rapporter fra samme undersøkelse når sammenhengen er dokumentert. Deltakeroverlapp alene kan også skyldes at flere studier bygger på samme datasett. Behold rapportenes egne ID-er. Sjekk også om én rapport inneholder flere selvstendige studier. La tvil om overlapp stå synlig.
- Vis antall per trinn, uavklarte treff og eventuelle hull i eksporten. Når oppgaven krever et [PRISMA-flytdiagram](https://www.prisma-statement.org/prisma-2020-flow-diagram), velg malen for ny eller oppdatert oversikt. Skill søk i databaser og registre fra andre kilder. En oversikt over tellingene alene dokumenterer verken fullstendig dekning eller kvalitet.

## Start fra en Zotero-eksport

Har du mange treff, kan [importverktøyet](../scripts/klargjor_utvalg.py) opprette en lokal utvalgslogg fra CSL JSON. Har du bare noen få treff, gå direkte til den manuelle loggen nedenfor.

1. Eksporter én liste per søk. Behold originalene. Kontroller at eksportene har `id` og `title` og at de inneholder de opprinnelige treffene. Hvis biblioteket allerede er ryddet for dubletter, beskriv dekningen som den er.
2. Kopier [øvingsloggen](../assets/litteraturutvalg.json) til et eget arbeidsområde som `plan.json`. Bytt ut spørsmålet, kriteriene og søkene. Start en ny logg med tom `records`-liste. Ved en oppdatering, legg nye søk med nye ID-er til en kopi av forrige logg og behold de tidligere vurderingene.
3. Kjør fra skillmappen med de faktiske filstiene. Eksemplet bruker søke-ID-ene A og B og et ledig utfilnavn.

~~~sh
python -X utf8 scripts/klargjor_utvalg.py plan.json --export A a.json --export B b.json --output utvalg.json
~~~

Nye rader får `pending_screen` og en ID satt sammen av søke-ID og plass i eksporten. `original_id` viser til posten i den aktuelle filen. Tittel og eventuell DOI følger med. Notater og sammendrag blir igjen i originalen. Bruk den til selve vurderingen. `possible_duplicates` viser treff med sammenfallende DOI blant postene som ennå ikke er merket som dubletter. Vurder også treff uten DOI.

Se etter manglende poster i `export_gaps` før du begynner. Ved avbrutt eksport, rett eksporten og lag en ny fil fra planen du startet med. Ikke importer samme søk en gang til i en logg som allerede har poster for søket. Kontroller antall og opphav mot de uendrede eksportene.

## Kontroller tellingene lokalt

Bruk [øvingsloggen](../assets/litteraturutvalg.json) som mal for et gjennomført søk. Arbeid på en kopi utenfor skillmappen. Før `question` og `criteria` som tekst. Hvert søk trenger en unik `id`, `database`, `date` (ÅÅÅÅ-MM-DD), `query`, `filters` og det opprinnelige antallet `hits`. Registrer hvert eksporterte treff på en egen rad i `records` med unik `id`, søkets ID i `search`, `title` og én `status`. ID-er kan bestå av `a–z`, `A–Z` og sifre. Etter første tegn er også punktum, bindestrek og understrek tillatt, som i `A.1` og `kurs1`.

| Status | Hva som er gjort | Andre felt |
| --- | --- | --- |
| `duplicate` | Bekreftet dobbeltføring | `duplicate_of` peker direkte på beholdt ID. Oppgi `reason`. |
| `pending_screen` | Vurdering av tittel og sammendrag er åpen | |
| `excluded_screen` | Utelatt på tittel eller sammendrag | `reason` |
| `pending_retrieval` | Henting av rapport er påbegynt | |
| `not_retrieved` | Henteforsøket er avsluttet uten fulltekst | `reason` |
| `pending_full_text` | Rapporten er hentet, vurderingen er åpen | |
| `excluded_full_text` | Utelatt etter fulltekstlesing | `reason` og `location` |
| `included` | Inkludert etter fulltekstlesing | `location` og en liste med én eller flere `study_ids` |

Kjør [utvalgskontrollen](../scripts/sjekk_litteraturutvalg.py) fra skillmappen med Python 3.10 eller nyere.

~~~sh
python -X utf8 scripts/sjekk_litteraturutvalg.py assets/litteraturutvalg.json
~~~

Les `review` før du bruker tallene i `flow`. Kode 0 betyr at tellingen går opp, 1 viser åpne saker eller treff som mangler i eksporten og 2 betyr ugyldig logg. `not_retrieved` vises også når tellingen går opp. Skriptet forutsetter én rapport per treff som går videre til fulltekst. Hvis et treff viser til flere rapporter, må du avstemme dem separat. Skriptet leser bare loggen. Det kan ikke bekrefte identitet, kontrollere vurderingene eller fylle ut hele PRISMA-skjemaet.

Med eller uten Python, avstem hver overgang. I eksemplet gjenstår seks av sju treff etter én dublett. To utgår på tittel. Fire rapporter søkes opp i fulltekst. Én er utilgjengelig. Tre fulltekster vurderes og én utelates. De to inkluderte rapportene gjelder samme studie. Bruk `reports_by_study` som utgangspunkt for sammenligningen.

## Vis hva som gjenstår

Hvis `reused_original_ids` vises ved import, har flere rader i samme eksport samme opprinnelige nøkkel. Finn dem med rad-ID-ene før du kobler dem til et manus. Med `--match-titles` får du også `matching_titles` for like titler etter utjevning av mellomrom, tegnkoding og store og små bokstaver. `different_dois` betyr at gruppen inneholder ulike gjenkjennelige DOI-er. Det kan for eksempel være ulike utgaver. Behold radene fram til vurderingen.

Bruk `--details` for antall per søk. En dublett hører til søket som ga den aktuelle posten. Én studie kan likevel finnes i flere søk. Tell ulike studier på tvers av hele utvalget. For en kort oversikt uten titler eller utelatelsesgrunner kan du bruke `--text` med `nb`, `nn` eller `en`.

~~~sh
python -X utf8 scripts/sjekk_litteraturutvalg.py assets/litteraturutvalg.json --details
python -X utf8 scripts/sjekk_litteraturutvalg.py assets/litteraturutvalg.json --text nn
python -X utf8 scripts/lag_utvalgsfigur.py assets/litteraturutvalg.json utvalg.svg --language nb
~~~

[Figurverktøyet](../scripts/lag_utvalgsfigur.py) lager et redigerbart SVG-diagram med tekstalternativ. Velg et nytt filnavn. Kode 1 betyr at diagrammet er foreløpig. Kontroller ueksporterte treff og gjenstående vurderinger i hvert trinn. Et avsluttet henteforsøk uten fulltekst vises som «Ikke hentet», adskilt fra en utelatelse etter fulltekstlesing. Kode 2 betyr at figuren ikke ble laget.

Velg riktig [PRISMA 2020-mal](https://www.prisma-statement.org/prisma-2020-flow-diagram) hvis du trenger formell rapportering. Denne enkle figuren gjelder ett samlet utvalg. Oppgi søkekilder, oppdateringer og hovedgrunner for utelatelse separat. Sjekk `full_text_reasons` mot loggen før du deler en oppsummering. Grunnene kan inneholde private notater.
