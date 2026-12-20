# Kontroller en innlevering lokalt

Ta utgangspunkt i [sluttkontrollen](sluttkontroll.md). Les selve besvarelsen, identifiser hva oppgaven krever og avklar hvilke deler du faktisk har fått. En rask filkontroll er særlig nyttig ved flere krav, redigering i Word eller en siste sammenligning av to utkast. Behold originalen ved bestilling av kontroll alene.

## Slik gir du tilbakemelding

1. Start med avviket som betyr mest for innleveringen. Forklar kort hva brukeren bør gjøre først og hvorfor. Skill krav fra dine forslag.
2. Oppgi grunnlaget, for eksempel «Jeg har lest del 2 og vedlegg A. Oppgaveteksten krever også en litteraturliste, som ikke var med i utdraget.»
3. Vis krav, plassering, vurdering og ett konkret grep per vesentlig funn. Bruk elevens eller fagets begreper. Utelat personopplysninger. Gi ingen karakterprognose basert på antall avvik.
4. Etter en revisjon, kontroller stedet som ble endret og eventuelle følger for andre deler. Ved manuell gjennomgang uten Python kan du følge samme oppskrift.

## To utkast med samme krav

Kjør [sjekk_innlevering.py](../scripts/sjekk_innlevering.py) fra skillmappen med Python 3.10 eller nyere. Det fiktive [utkastet](../assets/innlevering/utkast.md) og [revisjonen](../assets/innlevering/revidert.md) har samme [krav og registrerte vurderinger](../assets/innlevering/krav.json). Bruk `--complete` bare når alle relevante deler foreligger.

~~~sh
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/utkast.md --requirements assets/innlevering/krav.json --complete --text nb
python -X utf8 scripts/sjekk_innlevering.py assets/innlevering/revidert.md --requirements assets/innlevering/krav.json --complete --text nb
~~~

| Kontroll | Før | Etter |
| --- | --- | --- |
| 80–115 ord med eksemplets unntak | 55 ord, 25 under kravet | 94 ord |
| Tabellhenvisning | L7 viser til tabell 2. Bildeteksten på L9 gjelder tabell 1. | L7 og L9 viser samme nummer |
| Uferdig tekst | TODO på L18 | Markøren er fjernet |
| Faglig vurdering etter lesing | Påstanden om at fire sluttet, krever svar på individnivå. | Revisjonen oppgir frafallet og avgrenser konklusjonen. |

Det siste punktet krever lesing. Sjekk [A1](../assets/ordliste-A1.txt) og [B3](../assets/ordliste-B3.txt). At antallet som oppga bruk endret seg fra ni til fem, forteller ikke hvem som endret vane. Ved spørsmål om kildeteksten, bruk [kontroll av sitater og tall](kildebelegg.md).

## Bruk på egen fil

~~~sh
python -X utf8 scripts/sjekk_innlevering.py besvarelse.docx --cross-references --anonymous --text nb
~~~

Utelat `--text nb` for JSON, eller bruk `--text en` for engelsk. Filen leses lokalt. Kode 0 betyr ingen varsler innenfor valgt omfang, 1 betyr funn eller hull i uttrekket og 2 betyr ugyldige inndata eller lesefeil. En rapport med delvis dekning kan ha null varsler.

- **Tekst og Markdown.** `L5` betyr linje 5 i UTF-8-filen. Markdown støtter vanlige overskrifter, enkle tabeller med loddrette streker og avgrensede kodeblokker. Et enkelt dokumenthode med feltnavn og verdier mellom `---` og `---` eller `...` holdes utenfor tellingen, sammen med avgrenset kode. Mangler slutten på et slikt dokumenthode, regnes dekningen som delvis. Kontroller andre utvidelser manuelt.
- **Word.** `P5` betyr femte avsnitt i dokumentkroppen, inkludert tomme avsnitt og avsnitt i tabeller. Det er ingen sideangivelse. Kontrollen leser lagrede feltverdier, tar med innsatt tekst og utelater slettet og direkte skjult tekst. Kontroller sporede endringer, kommentarer, topptekst, bunntekst, noter og tekstbokser i Word. Les [Office-filer](office-filer.md) ved redigering.
- **PDF.** `PDF2-L5` viser til linje 5 i uttrekket fra fysisk side 2, med forsiden medregnet. Krever `pypdf`. Ingen OCR. Se på tabeller, leserekkefølge og sider uten lesbart tekstlag i originalen. For ren tekst og PDF må du kontrollere overskrifter og unntak fra ordtellingen manuelt.
- **Anonym innlevering.** `--anonymous` ser etter utvalgte mønstre for studentnummer, e-post og ORCID i filnavn og lest tekst, og etter forfatterfelt i Word og PDF samt siste redaktør i Word. I Markdown får du linjenumre for vanlige felt som `author`, `email`, `orcid` og `affiliation` i dokumenthodet. Et feltnavn kan gi treff også når feltet er tomt.
- **Topptekst og noter i Word.** Ved `--anonymous` sjekkes også synlig tekst i vanlige topp- og bunntekster, fotnoter og sluttnoter. Disse avsnittene holdes utenfor ordtellingen. `footer1-P2` betyr andre avsnitt i den lagrede bunnteksten `footer1`. Sjekk selv hvor bunnteksten vises i dokumentet. Se også etter navn i dokumentet, filnavnet, kommentarer, sporede endringer, skjulte egenskaper, lenker, bilder og vedlegg. Selv null treff krever en egen vurdering.
- **Nummerering.** `--cross-references` sammenholder enkle nummererte figur- og tabelltekster som «Tabell 1. Antall» med omtaler som «se tabell 1». Kontroller sammensatte henvisninger, intervaller og unummererte figurer manuelt. Se på selve figuren før du vurderer innholdet.

## Lag en kravfil ved behov

Kopier eksemplet til et privat arbeidsområde. Fjern krav som ikke gjelder, og erstatt de fiktive vurderingene. Oppgi filen med `--requirements`. Alle hoveddelene er valgfrie. Bruk én eller flere.

- `words` har valgfrie heltallsgrenser `min` og `max`. Overskrifter og tabeller teller med med mindre du setter `include_headings` eller `include_tables` til `false`. I `exclude_sections` oppgir du en liste med overskrifter. Utelatelsen omfatter underavsnitt fram til neste overskrift på samme eller høyere nivå. Tvetydige treff gir uavklart ordgrense. Telling av sammensatte ord, tegn, desimaler og henvisninger kan avvike fra innleveringssystemet. Avgjør grensetilfeller med institusjonens egen teller.
- `cross_references` aktiverer nummerkontroll. Her kan du angi egne unntak med `exclude_sections`, for eksempel litteraturlisten.
- `sections` inneholder en unik `id` og alternative `titles` per del. `located` viser hvor en overskrift med innhold finnes. Les deretter om teksten gjør det oppgaven ber om.
- `criteria` inneholder én leservurdering per `id` og `requirement`. Bruk `met` eller `partial` med `location` og gjerne et kort `quote` fra samme avsnitt. Uten sitat kontrolleres bare at plasseringen finnes. Oppgi `reason` for `missing` eller `not_applicable`. Bruk `unknown` ved tvil. Skriv eventuelt neste grep i `action`. Bruk nøytrale ID-er uten navn.
- I JSON viser `recorded` leserens vurdering og `status` om den kan beholdes innenfor kontrollens omfang. Uten full dekning blir `missing` stående som `unknown`. Flyttede eller endrede sitater krever ny kontroll. Rapporten tar ikke med teksten i kravene, sitatene eller tiltakene. Bruk ID-en til å finne dem i din egen fil.
