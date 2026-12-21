# Litteraturmatrise og faglig syntese

Bruk en matrise når brukeren vil sammenligne studier eller finne et kunnskapshull. Ved screening og telling, bruk først [litteraturutvalg](litteraturutvalg.md). Ved kontroll av én påstand holder det ofte med [kildekontroll](kildekontroll.md).

## Bygg sammenligningen

1. Gjør forskningsspørsmålet om til noen få kolonner. For hver studie, registrer utvalg, metode, hva som ble målt, sammenligningsgrunnlag og tidspunkt. Legg til funn, usikkerhet og feilkilder som har betydning for svaret. Bruk rapport-ID og tekststed ved hvert funn.
2. Hold én studie samlet. Bruk delrader for flere utfall, måletidspunkter eller rapporter. Hvis du er usikker på om noen deltakere går igjen, vis hvordan dette kan påvirke tolkningen. Registrer versjon og tilgang, også ved sammendrag alene.
3. Skill mellom «målt til null», «ikke undersøkt» og «ikke oppgitt i utdraget». Et usikkert estimat er fortsatt et estimat. Sjekk retning på skalaen, enhet, nevner og tidsrom før du sammenligner. Behold originaltallet ved omregning.
4. Skriv på tvers av studiene. Forklar hva som går igjen, hva som spriker og hvilken forskjell i metode, utvalg eller måling som kan ha betydning. Vurder svakheter som frafall og selvrapportering i lys av påstanden de berører. Unngå å telle signifikante funn som stemmer for eller imot et tiltak.
5. Avgrens en kunnskapsmangel til gjennomgått materiale. Si hvilken observasjon som kunne avklart den. En metaanalyse krever i tillegg sammenlignbare effektmål, et mål på usikkerhet og håndtering av avhengige estimater.

## Øving med to fiktive rapporter

I [eksempelutvalget](../assets/litteraturutvalg.json) beskriver A1 og B3 samme kurs. Her er hele tekstgrunnlaget for øvelsen.

- **A1, tabell 1**. «I første semester oppga 9 av 14 studenter at de hadde brukt ordlisten siste uke.»
- **B3, metode s. 4**. «Åtte av de opprinnelige 14 studentene svarte i andre semester.»
- **B3, tabell 2**. «Fem av de åtte oppga at de hadde brukt ordlisten siste uke.»

| Studie og rapport | Tid og måling | Funn | Begrensning |
| --- | --- | --- | --- |
| kurs1, A1, tabell 1 | Første semester, oppgitt bruk siste uke | 9 av 14 | Selvrapportert |
| kurs1, B3, metode s. 4 | Andre semester, deltakelse i oppfølgingen | 8 av 14 | Seks svarte ikke ved oppfølgingen. |
| kurs1, B3, tabell 2 | Andre semester, oppgitt bruk siste uke | 5 av 8 | Vi mangler individuelle svarpar. |

**Mulig syntese.** «I første semester oppga 9 av 14 at de hadde brukt ordlisten siste uke. I andre semester oppga 5 av 8 det samme. Utdragene viser ikke hvem som endret bruk.»

Bruk [forskningsloggen](forskningsarbeid.md) til å kontrollere de enkelte påstandene. Hvis spørsmålet gjelder bedre læring, mangler det et mål på læring i disse utdragene.

### Sammenhold utvalg og belegg

Når loggen gjelder hele utvalget, bruk rapport-ID-ene fra utvalget som kilde-ID-er. [Eksempelloggen](../assets/ordlistebelegg.json) bruker utdragene ovenfor. Kjør [loggkontrollen](../scripts/sjekk_forskningslogg.py) fra skillmappen.

~~~sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --selection assets/litteraturutvalg.json
~~~

Gjennomgå treff utenfor utvalget, inkluderte rapporter som mangler eller er ubrukte, og åpne saker i begge logger. Når samme ID har ulike titler, kontroller at den faktisk gjelder samme rapport og utgave. Kilder utenfor utvalget teller ikke som støtte i denne kontrollen. For bakgrunnskilder eller en logg som bare dekker deler av materialet, utelat `--selection`. Les alltid tekststedene selv. En gyldig kobling mellom ID-er avgjør ikke om tolkningen er riktig.

## Lag og kontroller en redigerbar matrise

Bruk [matrisekontrollen](../scripts/sjekk_litteraturmatrise.py) lokalt med Python 3.10 eller nyere fra skillmappen. Du kan også bruke tabellen ovenfor manuelt. Begynn med den [utfylte CSV-filen](../assets/litteraturmatrise.csv) og [utdrag A1](../assets/ordliste-A1.txt) og [B3](../assets/ordliste-B3.txt).

~~~sh
python -X utf8 scripts/sjekk_litteraturmatrise.py assets/litteraturutvalg.json --matrix assets/litteraturmatrise.csv --ledger assets/ordlistebelegg.json --source A1 assets/ordliste-A1.txt --source B3 assets/ordliste-B3.txt --markdown funn.md
~~~

Tre rader viser to utfall i én studie. `different_denominators` peker på rad 2 og 4, der den samme bruken måles med ulike nevnere. Rad 3 beskriver svarandelen. Å summere de to brukstallene til 14 av 22 ville telt noen av de samme studentene to ganger. Prøv å endre 5 av 8 til 5 av 14 i en kopi. `count_mismatch` viser til rad 4 selv om 14 finnes i samme rapport.

### Bruk eget utvalg

~~~sh
python -X utf8 scripts/sjekk_litteraturmatrise.py utvalg.json --template min-matrise.csv
python -X utf8 scripts/sjekk_litteraturmatrise.py utvalg.json --matrix min-matrise.csv
~~~

1. Lag malen fra utvalgsloggen etter fulltekstgjennomgang. Den får én rad for hver kobling mellom studie og inkludert rapport. Et uferdig utvalg gir `selection_checks`. Importer som UTF-8 med semikolon eller velg `--delimiter comma` ved opprettelsen. Behold felt som tekst, særlig ID-er med innledende nuller.
2. Behold de fire første kolonnene `study_id`, `report_id`, `title` og `version`. Kopier hele raden for en ny gruppe, et nytt tidspunkt eller et annet utfall i samme studie og rapport. Endringer i kriterier eller kildeopplysninger kan kreve en ny mal. Kontroller selv at kildeutgaven er uendret.
3. Fyll ut `sample`, `method`, `outcome`, `timepoint`, `group`, `location` og `limitation`. Hold betegnelsene på samme gruppe og utfall stabile over tid. Beskriv hva som mangler når kilden er taus. Oppgi hvilken del av materialet du faktisk undersøkte. Velg en status etter tabellen nedenfor.
4. Kjør kontrollen igjen. `review` viser hvilke rader som trenger ettersyn. Radnumrene teller CSV-poster med overskriften som rad 1. Bruk gjerne `--markdown ny-fil.md --language nn` for å lese tabellen samlet. Velg `nb` (standard), `nn` eller `en`. Innholdet du skrev, beholder sitt opprinnelige språk.

| `status` | Registrering |
| --- | --- |
| `count` | Skriv hele tall i `numerator` og `denominator`. 0 av 14 er et målt resultat. Nevneren må være positiv. |
| `text` | Skriv funnet i `finding`. Behold enheter, retning og usikkerhet også ved gjennomsnitt og andre estimater. |
| `not_measured` | Kilden viser at utfallet ikke ble undersøkt. |
| `not_reported` | Resultatet mangler i materialet du har lest. |
| `unclear` | Avklar tolkningen før du bruker resultatet. |

La tallfeltene stå tomme utenom `count`. Ved manglende eller uklare funn forklarer du situasjonen i `limitation`. Tom status betyr at registreringen gjenstår.

### Tolk kontrollen

- **Uten logg** betyr `scope: matrix` at kontrollen gjelder struktur og utvalg. Les gjentatte målinger og mulig overlapp på tvers av rapporter. Ulike nevnere over tid er en opplysning som må tolkes. Lik nevner dokumenterer heller ikke at de samme personene svarte.
- **Med `--ledger`** trenger hvert tall- og tekstfunn en `claim_id`. Bruk ett støttende sitat fra en lest fulltekst eller et utdrag med samme påstand, rapport og tekststed. `linked_rows` angir koblingen. Sjekk tallavvik separat. `shared_result` betyr at samme sitat og resultat fra én rapport er brukt for flere studier. Ved `ledger_review`, kjør loggkontrollen ovenfor for detaljene.
- **Med `--source`** oppgir du én lokal fil per rapport. Et sitat må finnes ordrett i den valgte filen for å brukes i radkontrollen. Et tilnærmet treff gir et kontrollpunkt. Les [begrensningene for kildetekst og PDF](kildebelegg.md). Et treff bekrefter verken plasseringen i en navngitt tabell eller hva tallet betyr.
- **Filer og deling**. Kode 0 betyr fullført operasjon, 1 betyr åpne kontrollpunkter og 2 betyr ugyldige data eller filfeil. Markdown kan skrives også ved kode 1. Les i så fall listen over åpne kontrollpunkter over tabellene. Velg nye filnavn. CSV og Markdown kan inneholde privat fritekst. Les gjennom dem før deling. Bruk lokale ID-er uten personopplysninger.
