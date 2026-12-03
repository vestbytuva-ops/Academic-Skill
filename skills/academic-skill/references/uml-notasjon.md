# Velg og bruk UML-diagram

Gå til [lesing](#les-et-klassediagram), [modellering](#lag-et-klassediagram), [notasjon](#notasjon-for-klassebokser-og-forbindelser) eller [generering og eksport](#generer-og-kontroller-diagrammet).

| Spørsmål | Velg | Kontroller |
| --- | --- | --- |
| Hvilke klasser inngår, hva lagrer de, og hvordan henger de sammen? | Klassediagram | Sjekk klassens medlemmer, hva som arves og multiplisiteten ved begge ender. |
| Hva skjer når noen utfører én bestemt handling? | Sekvensdiagram | La tiden gå nedover. Følg meldingene, og vis viktige avvik i en `alt`-blokk. |
| Når går et objekt fra én tilstand til en annen? | Tilstandsdiagram | Navngi tilstander med status og merk overganger med hendelse og eventuelt vilkår. |
| Hvilke handlinger og valg inngår i arbeidsflyten? | Aktivitetsdiagram | Gi handlingene verb og sjekk at greinene har tydelige vilkår. |
| Hva vil hver aktør oppnå med systemet? | Brukstilfellediagram | Plasser systemets brukstilfeller innenfor systemgrensen og aktørene utenfor. |

## Les et klassediagram

1. Forklar kort hvilken del av systemet diagrammet modellerer. Bruk klassene til å navngi typene objekter systemet håndterer. Knytt gjerne klassen `Kursressurs` til et konkret objekt, som en bestemt videoleksjon med sin egen tittel.
2. Les klassens navn øverst, attributtene i midten og operasjonene nederst. Bruk parentesene til å identifisere en operasjon. Forklar hva de viste parameterne, returtypene og synlighetssymbolene forteller.
3. Følg arvepilen mot superklassen. Forklar hva underklassen har felles med superklassen, og hvilke medlemmer underklassen selv tilfører eller omdefinerer. En abstrakt klasse kan ha attributter og implementerte metoder. Opprett objektene fra konkrete underklasser. Se etter kursiv eller tydelig abstraktmarkering.
4. Oversett hver forbindelse til regler for virkelige objekter. Velg ett objekt ved den ene enden, les tallet ved den andre og bytt så retning. I `Henvisning "0..*" -- "1" Kilde` viser hver henvisning til én kilde, og hver kilde kan ha null eller flere henvisninger. Ved en diamant må du også forklare hva som skjer med delene når helheten opphører.
5. Skill det du kan lese direkte fra det du antar om koden eller fagområdet. Oppgi hvilke ender eller symboler som er umerket eller uleselige. I veiledning, la eleven prøve å lese én forbindelse eller plassere én multiplisitet før du gir fasit når eleven ber om å øve selv.

## Lag et klassediagram

1. Ta utgangspunkt i oppgaveteksten, koden eller den eksisterende figuren. Velg et passende detaljnivå. I en oversiktsmodell er relevante typer, forbindelser og regler ofte nok. Legg til signaturer og innsynskontroll når modellen skal beskrive en implementasjon eller oppgaven ber om det.
2. Gi hver klasse ett tydelig substantiv som navn. Bruk attributter for enkle opplysninger om objektet og egne klasser for begreper med selvstendig identitet, ansvar eller forbindelser. Bruk navnestilen i oppgaven eller koden. Gi operasjoner navn som beskriver hva de gjør. Velg typer som passer verdiene, for eksempel `String` for en kode med ledende nuller og `Boolean` for ja/nei.
3. Bruk arv når underklassen faktisk er en type av superklassen. Flytt felles medlemmer opp én gang, og vis egne eller omdefinerte medlemmer i underklassen. Merk superklassen som abstrakt når modellen krever at bare spesialiseringene kan instansieres.
4. Bruk en vanlig assosiasjon når objektene er knyttet til hverandre. Velg aggregasjon når det er relevant å vise en helhet med selvstendige deler. Velg komposisjon ved eksklusivt eierskap og når delobjektene som fortsatt tilhører helheten, slettes sammen med den. La krav til eierskap og livsløp avgjøre symbolet.
5. Fastsett minimum og maksimum i begge retninger uavhengig av hverandre. Undersøk om et objekt kan stå uten partner, om ett objekt kan knyttes til flere, og om det finnes en øvre grense. Synliggjør antakelser om uavklarte regler. Velg vanlige fagbegreper for forbindelser, for eksempel `behandler` eller `består av`.

## Notasjon for klassebokser og forbindelser

Et attributt kan skrives som `-tittel: String`. En operasjon kan skrives som `+endreTittel(nyTittel: String): void` eller `+tellSeksjoner(): Integer`. Vis `void` når modellen eller språket bruker det for en operasjon uten returverdi. Følg oppgavens konvensjon når den bruker forenklede klassebokser.

| Synlighet | Betydning |
| --- | --- |
| `+` | Offentlig |
| `-` | Privat for klassen |
| `#` | Beskyttet for klassen og dens underklasser |
| `~` | Synlig innenfor pakken |

Ved modellering fra kode skal synligheten gjenspeile språkets faktiske regler eller uttrykt design. I Python er en innledende understrek en konvensjon for intern bruk. Hvis synlighet er ukjent eller utelatt i en forenklet oppgave, kan symbolet stå tomt.

| Forbindelse | Tegn og retning | Tolkning |
| --- | --- | --- |
| Generalisering (arv) | Heltrukken linje med hul trekant ved superklassen | En `Artikkel` er en `Kursressurs`. Multiplisitet hører til forbindelser mellom instanser. |
| Assosiasjon | Heltrukken linje, eventuelt med navn | En `Redaktør` følger opp en `Kursressurs`. Vis navigerbarhet bare når det er relevant. Les multiplisitet begge veier uansett. |
| Aggregasjon (delt aggregering) | Hul diamant ved helheten | En `Samling` grupperer kursressurser som også kan eksistere uavhengig. Grupperingen i seg selv sier lite om hvor mange samlinger ressursen kan tilhøre. |
| Komposisjon (sammensetning) | Fylt diamant ved helheten | En `Seksjon` har høyst én samling som eier om gangen. Sletting av en samling fjerner seksjonene den fortsatt eier. |

| Multiplisitet | Antall objekter ved enden der tallet står |
| --- | --- |
| `0..1` | Null eller én |
| `1` | Nøyaktig én |
| `2` | Nøyaktig to. Bruk tallet du trenger. |
| `*` eller `0..*` | Null eller flere |
| `1..*` | Én eller flere |
| `2..5` | To til fem, begge grenser med |

## Generer og kontroller diagrammet

Bruk én modell for alle ønskede formater. For vanlige klassediagrammer, fyll ut [JSON-eksemplet for digitale kurssamlinger](../assets/klassediagram.json) med oppgavens egne klasser og forbindelser. `attributes` bruker `name`, `type` og `visibility`. `operations` bruker `name`, `visibility`, `parameters` med navn og type, og `returns`. Bruk `abstract: true` for en abstrakt klasse. `position: [x, y]` er valgfritt for manuell plassering i draw.io.

For `inheritance` er `from` underklassen og `to` superklassen. For `aggregation` og `composition` er `from` helheten. `from_count` står ved `from`, og `to_count` står ved `to`. Bruk tekstverdier som `"0..8"` for antall. La umerkede ender, typer og synlighet stå tomme når oppgaven utelater dem.

Kjør [generatoren](../scripts/make_class_diagram.py) fra skillmappen med Python 3.10 eller nyere. Velg utfilen brukeren trenger. Uten utfil sjekker skriptet modellen.

```sh
python scripts/make_class_diagram.py assets/klassediagram.json
python scripts/make_class_diagram.py assets/klassediagram.json kurs.puml
python scripts/make_class_diagram.py assets/klassediagram.json kurs.mmd
python scripts/make_class_diagram.py assets/klassediagram.json kurs.drawio
```

Hvis Python er utilgjengelig eller diagrammet trenger notasjon utover generatorens felter, skriv redigerbar UML-kilde direkte etter de samme reglene. Bruk PlantUML for mer presis UML-notasjon eller Mermaid for forhåndsvisning i Markdown. Se også [kort PlantUML-eksempel](../assets/klassediagram.puml).

Sjekk modellen mot oppgaveteksten selv om JSON-kontrollen består. Les forbindelsene begge veier, prøv et tilfelle med null når enden er valgfri, og prøv øvre grense når den er endelig. Prøv å slette helheten i et tenkt eksempel hvis det er viktig å skille aggregasjon fra komposisjon. Åpne diagrammet når du kan, og sjekk at klassefeltene, linjene, symbolene og tallene er lesbare. Ved feil i et eksisterende diagram, vis hvilket symbol eller hvilken ende som skal korrigeres og hva regelen blir med korrigeringen.

## Lokal eksport

Kjør fra skill-mappen. PlantUML-verktøyet leser en selvstendig `@startuml`-blokk og velger bildeformat fra endelsen på utfilen. Sett inn stien til din PlantUML-JAR. Har du Mermaid i Markdown-editoren, kan du lime inn innholdet fra `.mmd`-filen i en kodeblokk merket `mermaid`. Med Mermaid CLI kan du også eksportere den lokalt.

```sh
python scripts/render_plantuml.py assets/klassediagram.puml klassediagram.svg --jar /sti/til/plantuml.jar
mmdc -i assets/utkast-tilstand.mmd -o utkast-tilstand.svg
```

[Video om klassediagrammer fra Lucid Software](https://www.youtube.com/watch?v=6XrL5jXmTwM) · [OMG UML 2.5.1](https://www.omg.org/spec/UML/2.5.1) · [PlantUML](https://plantuml.com/class-diagram) · [Mermaid](https://mermaid.js.org/syntax/classDiagram.html)
