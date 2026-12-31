# PowerPoint-design og animasjon

Bruk denne arbeidsflyten for PowerPoint-filer, visuell revisjon av en presentasjon og bestillinger om animasjon. Bruk [presentasjonsveiledningen](presentasjoner.md) for innhold og taletid. Bruk [Office-veiledningen](office-filer.md) for filtilgang og håndtering av originalen.

## Velg et visuelt uttrykk

1. Finn ut hva publikum skal se, forstå eller sammenligne. Ta utgangspunkt i målgruppe, visningsflate, taletid og eventuell mal. Bruk bredformat når det passer visningsflaten og brukeren ikke har valgt format.
2. Velg typografi, farger, marger og bildestil som passer emnet. Bruk en tydelig komposisjon med et hovedmotiv, en figur eller et hierarki i teksten. Varier layout etter innholdet, for eksempel en typografisk åpning, et bredt kildebilde eller en graf med plass til å lese aksene.
3. Hold tekster, diagrammer og tabeller redigerbare når verktøyet støtter det. Bruk motiver som forklarer innholdet eller gir det en sammenheng. Bruk tilgjengelige bilder med kjent opphav når de trengs. Behold kilde, enhet og forbehold der publikum trenger dem.
4. Planlegg bevegelsen sammen med talepunktene. Bestem hva publikum ser ved start, hva hvert klikk tilfører og hva som er synlig etterpå. Skriv navn på konkrete objekter og velg effekter før eksport.
5. Følg hver vei fra et elevvalg til en forklaring. Når et svar fortsatt tolker den samme figuren eller teksten, skal kilde og nødvendig kontekst være synlige på svarlysbildet. Ta med dette i en plan også når brukeren ikke ber om fil.

| Innhold | Visuell utforming |
| --- | --- |
| Tekst- eller bildeanalyse | Bruk en tydelig åpning med bilde eller sitat. La kilden få hovedplassen når publikum skal undersøke en detalj. Plasser tolkningen langs én marg med klar avstand til kildematerialet. |
| Data og resultater | Legg hovedgrafen på et rolig felt med god plass til akser og etiketter. Bruk en aksentfarge på funnet taleren omtaler. Behold samme skala og fargebetydning på neste lysbilde når publikum skal sammenligne. |
| Prosess eller forklaring | Bygg opp én figur med faste ankerpunkter. Bruk samme flytretning på tvers av lysbildene. Gi en viktig overgang, årsak eller endring mest plass. |

Vurder lysbildene både som miniatyrer og i visningsstørrelse. Se etter tydelig rytme mellom rolige og innholdstunge lysbilder. Hold samme marger der publikum skal sammenligne, og prøv et kortere tekstutdrag hvis lesbarheten krever mindre skrift.

### Velg et fortellergrep før du velger tema

Skisser to mulige forløp med samme kildemateriale. Prøv gjerne en av disse kombinasjonene.

- **Spørsmål og avsløring.** Vis én verdi med enhet, gruppe og tidspunkt. La publikum foreslå et sammenligningsgrunnlag. Flytt verdien til siden, legg til sammenligningen og forklar usikkerheten. Bruk [den redigerbare eksempelplanen](../assets/research/evidence-talk.json) når ett tall skal følge resonnementet.
- **Påstand og moteksempel.** La tittelen si hva materialet viser. Bruk et diagram i full bredde. Vis deretter den viktigste innvendingen med samme akser og enheter. Gjør datagrunnlag og usikkerhet synlig før du trekker en smalere konklusjon.
- **Nærlesing.** Sett et kort, kontrollert sitat eller et tillatt utsnitt i sentrum. Skill kildens ord fra egen tekst med plassering og skriftstørrelse. Oppgi side eller [tidsintervall og versjon](video-research.md). La publikum se konteksten før du tolker. Tilby en tekstbeskrivelse når bildet bærer informasjon.
- **Valg og ny prøve.** La publikum begrunne ett av to eller tre forslag, og koble hvert forslag til et eget lysbilde i PowerPoint. Gi en vei tilbake etter et moteksempel. I [søkeøvelsen](../assets/code/search-talk.json) følger markøren beregningen, og klassen får prøve en ny verdi etterpå. Se [veiledningen for klikk og overganger](fagpresentasjon.md#let-the-audience-choose-and-predict).

Vurder forslagene etter lesbarhet, hvor tydelig de viser belegget, og hva publikum kan gjenfortelle etterpå. Velg det enkleste som oppfyller formålet. Behold meningen også i utskrift. Marker et viktig datapunkt både med kontur og farge. Unngå at et diagram eller et sitat framstår sikrere enn kilden gir grunnlag for. Se [planfelter og kommandoer](fagpresentasjon.md) for tema, sitat, alternativ tekst, kildelenker og valg av bevegelse.

## Velg bevegelse etter innholdet

| Mål | Grep |
| --- | --- |
| La taleren forklare ett trinn av gangen | Bruk innfading på klikk. Vis forklaringen sammen med elementet den gjelder. |
| Vis en tidsretning eller en kolonne som vokser | Bruk retningsvis avsløring i leseretningen eller langs verdiaksen. La akse, enhet og sammenligningsgrunnlag være synlige først. |
| Flytt oppmerksomheten fra en oversikt til en detalj | Bruk Morph mellom to lysbilder. La et felles objekt skifte posisjon eller størrelse, og vis nye forklaringer etter overgangen. |
| Bytt ut en foreløpig figur eller formulering | La den tones ut før den neste kommer inn. Legg inn klikket på tidspunktet i manus der publikum skal se endringen. |

Start gjerne med 250–500 ms for innfading, 400–650 ms for retningsvis avsløring og 600–900 ms for Morph. Juster etter lesetid, avstand på skjermen og hvor mye som endrer seg. Der brukeren ønsker mindre bevegelse, velg rolig Fade eller en statisk komposisjon med klare markeringer. Bruk klikkstyring ved muntlig framføring når taleren trenger å bestemme tempoet. [Start, varighet og forsinkelse i PowerPoint](https://support.microsoft.com/en-us/powerpoint/set-the-start-time-and-speed-of-an-animation-effect)

## Lag en redigerbar PowerPoint-fil

Lag eller åpne grunnpresentasjonen med tilgjengelige presentasjonsverktøy. Hvis verktøyet kan legge til de ønskede PowerPoint-effektene og eksportere dem i den endelige filen, bruk det. Ellers eksporter en vanlig redigerbar `.pptx`, bruk [animasjonsskriptet](../scripts/animate_powerpoint.py) med Python 3.10 eller nyere og lever den animerte kopien. Skriptet kjører med standardbiblioteket og kan brukes på en PowerPoint-fil fra ulike eksportverktøy.

1. Navngi objektene i markeringsruten eller i presentasjonsverktøyet. Kjør `inspect` etter eksport for å finne de faktiske objektnavnene og ID-ene i filen. Nummereringen følger presentasjonsrekkefølgen.
2. Legg én oppføring per animert lysbilde i `slides` i en JSON-plan. Bruk [eksempelplanen](../assets/powerpoint-animasjonsplan.json) som utgangspunkt. For Morph, lag to påfølgende lysbilder med samme objekttype og samme unike navn som begynner med `!!`, for eksempel `!!Utvalg`. Flytt objektet eller endre størrelse på det på lysbildet som får overgangen. La objektet være synlig på begge. Morph legges på det andre lysbildet. [Objektnavn og Morph](https://support.microsoft.com/en-gb/powerpoint/morph-transition-tips-and-tricks)
3. Kjør `apply` med en egen utfil. Bruk `--replace-existing` når brukeren har bedt om å erstatte hele animasjons- eller overgangsblokken for et lysbilde i planen. Inspiser eksisterende effekter, overgangslyd og automatisk lysbildeframdrift før en slik erstatning.
4. Kontroller plassering og lesbarhet før og etter filbehandlingen. Åpne animasjonsruten og kjør den endelige filen som lysbildefremvisning dersom PowerPoint er tilgjengelig. Kontroller hva som vises ved start, hvilke effekter som går samtidig, klikkrekkefølgen og at Morph kobler de riktige objektene. Oppgi bare de kontrollene du faktisk fikk gjort. Filen inneholder også en Fade-overgang for visning uten Morph-støtte. [PowerPoint-versjoner med Morph-støtte](https://support.microsoft.com/en-us/powerpoint/training/use-the-morph-transition-in-powerpoint)

Kjør kommandoene fra skillmappen, eller bruk de faktiske stiene i økten.

```sh
python scripts/animate_powerpoint.py inspect grunnlag.pptx
python scripts/animate_powerpoint.py apply grunnlag.pptx plan.json animert.pptx
```

| Felt i planen | Verdi |
| --- | --- |
| `slide` | Lysbildenummer fra 1 i presentasjonsrekkefølgen |
| `transition.effect` | `fade` eller `morph`. Morph krever et foregående lysbilde. |
| `transition.option` | Valgfritt for Morph. `byObject` er standard. Velg `byWord` eller `byChar` hvis ord eller tegn skal flytte seg. |
| `transition.match` | Valgfri liste over unike `!!Navn` for Morph som skal finnes på begge lysbilder. |
| `transition.duration_ms` | Valgfri varighet i millisekunder. Standard er 650. |
| `animations[].target` | Nøyaktig objektnavn eller numerisk form-ID fra `inspect`. Bruk ID hvis flere objekter har samme navn. |
| `animations[].effect` | `fade-in` (standard), `fade-out`, `wipe-from-left`, `wipe-from-right`, `wipe-from-top` eller `wipe-from-bottom` |
| `animations[].start` | `on-click` (standard) åpner en ny klikksekvens. `with-previous` deler tidsgruppen til forrige effekt. `after-previous` venter til hele den forrige tidsgruppen er ferdig. Hvis første effekt bruker en av de to sistnevnte verdiene, starter sekvensen ved lysbildeinngang. |
| `animations[].duration_ms` | Valgfri varighet i millisekunder. Standard er 400. |
| `animations[].delay_ms` | Valgfri forskyvning fra starten av tidsgruppen, i millisekunder. Standard er 0. |

Eksempelplanen bruker tre lysbilder. Navngi spørsmålet `Spørsmål` på det første. Bruk `!!Utvalg` på begge de to første lysbildene for å flytte hovedfiguren. På lysbilde to vises `Måleserie` og `Måleenhet` i samme gruppe, før `Funn` tones inn. På lysbilde tre tones `Foreløpig utsagn` ut før `Avgrenset konklusjon` vises.

Hvis verktøyene bare kan lage en statisk fil eller et manus, lever det brukeren kan bruke videre. Skriv en kort animasjonsplan med objekt, effekt, start og varighet når animasjon var bestilt.

### Sjekk hva som faktisk passer sammen

Dupliser lysbildet og endre bare det som forklarer forskjellen. Hvis du vil kontrollere navneparet i filen, bruk en plan som denne for [eksempelfilen](../assets/research/evidence-talk.json) eksportert uten bevegelse.

```json
{
  "slides": [
    {
      "slide": 3,
      "transition": {
        "effect": "morph",
        "option": "byObject",
        "match": ["!!Delayed"],
        "duration_ms": 850
      }
    }
  ]
}
```

Med `match` avbryter verktøyet hvis et oppgitt navn mangler, forekommer flere ganger, viser til ulike typer eller trenger manuell vurdering. Kontrollen gjelder de navngitte objektene. PowerPoint kan også koble andre objekter automatisk. Uten `match` virker eldre planer som før. Bruk [objekter, ord eller tegn](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-pptx/22e711ee-35a7-42cb-b87c-1c277ec11070) etter hva publikum skal følge. Ved faglige sitater må ordlyden alltid kunne leses samlet.

`inspect` viser `transition_info` og `morph_pairs`. `candidate` betyr at navnet og typen ser ut til å passe. Se etter `missing`, `duplicate`, `type_mismatch`, `inspect_manually` og `chart_cross_fades`. Et redigerbart diagram kan tones over i et annet. Vil du følge et bestemt funn, lar du diagrammet stå og flytter en separat, navngitt markør.

Kontroller tre ting hver for seg. Finn riktig overgang og reserve i filen. Åpne og lagre en kopi i målprogrammet, og sjekk tekst, diagramdata, lenker og notater. Spill så av overgangen og følg objektet mellom start og slutt. Fortell hvilke trinn du har kontrollert. Hvis mottakerens program er ukjent, kan du levere en egen statisk kopi. En innebygd Fade-reserve garanterer ikke at alle programmer bruker den.
