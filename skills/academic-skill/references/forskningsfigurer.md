# Forskningsfigurer

Start med spørsmålet figuren skal besvare, hvilken sammenligning leseren trenger og hvor figuren skal brukes. En figur kan vise en modell, en arbeidsprosess eller et målt resultat. Merk en prinsippskisse som skisse. Bruk bare dokumenterte verdier i et resultatdiagram.

## Velg framstilling

| Hva leseren skal se | Aktuell figur | Kontroll |
| --- | --- | --- |
| Endring i samme enheter | Forbundne punkter per enhet når dette kan vises forsvarlig | Koble de riktige målingene og vis hvordan frafall er håndtert. |
| Forskjeller mellom estimater | Punkt med vannrett intervall for hver gruppe | Samme enhet og intervalltype i hele panelet. Vis relevant referanseverdi. |
| Fordeling | Punktdiagram, histogram eller boksplott | Begrunn inndelingen og forklar hva grensene viser. Unngå identifiserbare enkeltpunkter. |
| Sammenheng | Spredningsdiagram | Undersøk avvik og overlagte punkter. En trendlinje trenger metode og grunnlag. |
| Antall per kategori | Stolpediagram eller tabell | Stolpelengden krever nullpunkt. Behold kategorier med null og skill dem fra manglende data. |
| Metode eller begreper | [Redigerbart flytskjema](visuelle-arbeidsmater.md) | Forklar hva pilene betyr og skill hypoteser fra observerte sammenhenger. |

## Kontroller tallene før tegning

1. Finn tabell, fil, ark og celleområde eller analysekode for hver serie. Noter versjon og utvalg, måleenhet, tidspunkt, fortegn og eventuelle omregninger. Ved bearbeiding av rådata, bruk [kvantitativ analyse](kvantitativ-analyse.md).
2. Velg samme målestokk i paneler som skal sammenlignes direkte. Merk logaritmisk skala og forklar hvilken verdi som betyr ingen forskjell. For differanser er den vanligvis 0, for forholdstall 1. Kontroller at endepunkter og usikkerhet er med.
3. Skill standardavvik, standardfeil, konfidensintervall og variasjonsbredde. Behold asymmetriske grenser. Når typen er ukjent, be om definisjonen eller vis bare bekreftede punkter. En sammenligning av to gruppers intervaller gir ikke alene et intervall for forskjellen.
4. Unngå at farge alene bærer betydningen. Bruk direkte etiketter, linjetype eller ulike symboler. Skriv en kort alternativ tekst som forklarer sammenligningen og det viktigste mønsteret. Tilby verdiene som tabell ved behov.

## Lever figur, bildetekst og kontroll

La bildeteksten forklare hva som er målt, hos hvem, når, antall der det er kjent, hva symboler og intervaller betyr og hvilket grunnlag figuren bygger på. Skill figurens innhold fra tolkningen i brødteksten. Oppgi manglende opplysninger. Unngå årsaksspråk uten tilstrekkelig design.

Les tilbake minste og største verdi, et punkt fra hver serie og eventuelle intervallgrenser. Sjekk retning og nevner mot resultatteksten. Åpne eksporten i en annen leser når det er mulig og kontroller utsnitt, etiketter og kontrast i tiltenkt størrelse. Behold en redigerbar original når brukeren trenger det. Bruk [datarapporter](datarapporter.md) for innebygde Office-diagrammer og [fagpresentasjoner](fagpresentasjon.md) for lysbilder.

## Lag en redigerbar intervallfigur

Bruk [eksempeldataene](../assets/intervallfigur.json) som mal for estimater med kjente grenser. Fyll ut `title`, `category` for radetikettene, `axis` med mål, enhet og retning, `interval` med hva grensene betyr og `source` med kilden. `language` er `nb` eller `en`. Oppgi en eventuell `reference` som tall. Dette blir en stiplet linje. Utelat feltet hvis ingen slik verdi er relevant.

Hver rad trenger en unik `label`, et `estimate` og de faktiske endepunktene `low` og `high` som JSON-tall med punktum som desimaltegn. Endepunktene angir posisjoner på aksen. For et estimat på 1,3 med grenser fra 0,2 til 2,5 bruker du `0.2` og `2.5`. Kontroller at skalaen er lineær og at hvert estimat ligger innenfor sine grenser.

Kjør [figurverktøyet](../scripts/lag_intervallfigur.py) fra skillmappen med Python 3.10 eller nyere og velg en ny fil i en eksisterende mappe.

~~~sh
python scripts/lag_intervallfigur.py assets/intervallfigur.json ../leseskaar.svg
~~~

Åpne SVG-filen og kontroller tallkolonnen, aksen og kilden i endelig størrelse. Tekster, linjer og punkter kan redigeres i en SVG-editor. Ved endrede tall bør du endre datakopien og bygge figuren på nytt. Verktøyet beregner ingen intervaller eller samlede effekter. Ved behov for logaritmisk akse eller andre intervalltyper som ikke omslutter punktet, velg et annet tegneverktøy.

**Alternativ tekst til øvingsfiguren.** Forskjellen i leseskår mellom gruppe A og B er størst etter åtte uker, med et estimat på 1,8 poeng. Intervallene ved kursstart og oppfølging omfatter null. Tallene er fiktive.
