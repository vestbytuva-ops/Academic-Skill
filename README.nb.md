# Academic Skill

[English](README.md) · [Installasjon for hver agent](docs/Compatibility.md) · [Testresultater](docs/Validation.md)

Academic Skill er én ferdighet for skole- og studiearbeid på norsk og engelsk. Velg `academic-skill` og skriv hva du trenger. Den kan kombinere arbeidsmåtene i samme oppgave, for eksempel sjekke om en kilde støtter konklusjonen din og hjelpe deg med å presentere resultatet muntlig.

## Installer i Codex

Fra denne lokale utgaven kan du kjøre `npx skills add . --skill academic-skill -a codex --copy -y` i repoets rot. For å installere i et annet prosjekt kan du erstatte punktumet med den absolutte stien til denne mappen. Med Node.js og npm kan du også installere versjonen som ligger på GitHubs standardgren:

```sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex --copy -y
```

Legg til `-g` hvis du vil bruke den i alle prosjektene dine. Åpne en ny Codex-chat og velg **Academic Skill** med `$academic-skill`. Har du en lokal versjon, kan du bytte ut nettadressen med stien til prosjektmappen. [Andre plattformer og oppgradering fra versjon 3](docs/Compatibility.md)

## Installer i andre CLI-er

Velg klientene du bruker, for eksempel Claude Code, Gemini CLI, OpenCode, Cursor, GitHub Copilot eller Kimi Code CLI. De bruker den samme `academic-skill`-mappen. [Kommandoer og manuell innlasting](docs/Compatibility.md#install-in-several-cli-clients)

## Installer i Claude

Velg pakken for v4.6.0 som passer til menyvalget ditt i Claude. Last ned ZIP-filen og last den opp der.

- **Skills → Upload a skill** · [academic-skill.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v4.6.0/academic-skill.zip)
- **Plugins → Upload a plugin** · [academic-skill-claude-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/download/v4.6.0/academic-skill-claude-plugin.zip)

## Hva kan du be om?

| Oppgave | Hva du kan få hjelp med | Veiledning |
| --- | --- | --- |
| Forstå oppgaven | Tolk verbene i oppgaveteksten og gjør vurderingskriterier om til konkrete handlinger. | [Oppgaveforståelse](skills/academic-skill/references/oppgaveforstaelse.md) · [Norsk skole](skills/academic-skill/references/norsk-skole.md) |
| Beholde egen stemme | Finn trekk i egne skriveprøver og velg hva du vil ta vare på. | [Personlig skrivestemme](skills/academic-skill/references/personlig-stemme.md) |
| Skrive fagtekst | Lag en disposisjon, begrunn et argument og vurder en innvending. | [Akademisk skriving](skills/academic-skill/references/skriving.md) · [Engelsk fagspråk](skills/academic-skill/references/english.md) |
| Språkvaske | Gjør et avsnitt tydeligere og behold meningen, sitatene og forbeholdene. | [Språkvask](skills/academic-skill/references/sprakvask.md) |
| Få tilbakemelding | Finn tekststedene der utkastet oppfyller et kriterium eller trenger mer arbeid. | [Tekstkritikk](skills/academic-skill/references/kritikk.md) |
| Kontrollere kilder | Sjekk påstander mot kildene og forklar hva som står uavklart. | [Kildekontroll](skills/academic-skill/references/kildekontroll.md) |
| Planlegge og gjennomgå forskning | Dokumenter litteratursøk, knytt påstander til belegg og før logg over fagfellekritikk og revisjon. | [Forskningsarbeid og forskningslogg](skills/academic-skill/references/forskningsarbeid.md) |
| Lære et begrep | Få et eksempel og en oppgave du kan prøve selv. | [Læringsveiledning](skills/academic-skill/references/laering-og-eksamen.md) |
| Øve til eksamen | Tren muntlig med ett spørsmål om gangen eller lag øvingskort fra notatene. | [Eksamensøving](skills/academic-skill/references/laering-og-eksamen.md) |
| Forberede en presentasjon | Fordel taletiden, velg lysbilder og knytt talepunktene til belegget. | [Presentasjoner](skills/academic-skill/references/presentasjoner.md) |
| Lage en fagpresentasjon | Gjør funn om til redigerbare lysbilder med konklusjoner i titlene, diagram, kildehenvisninger og talernotater. | [Fagpresentasjoner](skills/academic-skill/references/fagpresentasjon.md) |
| Designe og animere PowerPoint | Lag en redigerbar presentasjon med klikkstyrte effekter og Morph mellom lysbilder. | [PowerPoint-design og animasjon](skills/academic-skill/references/powerpoint-design.md) |
| Arbeide med et LaTeX-manus | Rediger et flerdelt manus med BibTeX og bygg PDF med en lokal motor. | [LaTeX-veiledning og manusmal](skills/academic-skill/references/latex-manuskript.md) |
| Skrive eller forenkle kode | Beregn verdier fra eksisterende data, samle regler som kan endres, og sjekk at koden oppfører seg som ønsket. | [Enkel programmering](skills/academic-skill/references/enkel-programmering.md) |
| Arbeide med Office | Behandle et celleutdrag, et Word-dokument eller en presentasjon med tilgjengelige verktøy. | [Office-filer](skills/academic-skill/references/office-filer.md) |
| Lage en datarapport | Bruk én talltabell til Word med redigerbart diagram, Excel med formler eller en utskriftsklar PDF. | [Rapportverktøy og eksempel](skills/academic-skill/references/datarapporter.md) |
| Lage en PDF eller et ark til utskrift | Gi rapporten en lesbar tekstspalte eller arbeidsarket plass til håndskrift. Kontroller sideskift og lesbarhet i gråtoner etter eksport. | [PDF og utskrift](skills/academic-skill/references/pdf-og-utskrift.md) |
| Lese, tegne eller vurdere et UML-klassediagram | Forklar klassefeltene og forbindelsene, sjekk multiplisitet begge veier eller lag en redigerbar modell. | [UML-klassediagrammer](skills/academic-skill/references/uml-notasjon.md) |
| Kontrollere sluttproduktet | Sjekk at tall, sitater og henvisninger stemmer og at oppgaven er besvart. | [Sluttkontroll](skills/academic-skill/references/sluttkontroll.md) |

> Vi har fire minutter. Hjelp meg å sjekke hva undersøkelsen viser og lage en disposisjon med talepunkter.

## PowerPoint-design og animasjon

Bruk samme skill til å forme typografi, komposisjon og tempo. Skriptet som følger med, kjører med Python 3.10 eller nyere og legger redigerbare Fade- og Wipe-effekter på former og tekst. Start effektene på klikk, samtidig eller etter hverandre. Morph kan flytte eller skalere et felles objekt mellom lysbilder. Skriptet lagrer en egen `.pptx`-fil med en Fade-overgang for visning uten Morph-støtte. [Animasjonsverktøy og eksempelplan](skills/academic-skill/references/powerpoint-design.md#lag-en-redigerbar-powerpoint-fil)

> Bruk `$academic-skill` til å lage en PowerPoint med fem lysbilder fra notatene mine. Bruk Morph til å flytte kildebildet fra en oversikt til et nærbilde, og vis etikettene på klikk.

## Enkel programmering

Be Academic Skill skrive en liten løsning eller forenkle eksisterende kode. Den bruker inndata, data og innstillinger fra prosjektet for verdier som kan endre seg. Faste regler skal være lette å finne. Når oppgaven gjelder spillkode, bruker den også veiledningen for spillmotoren.

> Bruk `$academic-skill` til å forenkle startposisjonen i Pygame-prosjektet mitt. Beregn den fra det faktiske spillområdet og sjekk at det fungerer når jeg endrer vindusstørrelsen.

## Visuelle arbeidsmåter

Velg `$academic-skill` i Codex eller `/academic-skill` ved egen skillinstallasjon i Claude Code. Be om et pikselikon, et redigerbart draw.io-diagram eller UML i PlantUML eller Mermaid. Standardinstallasjonen og begge Claude-pakkene inneholder skript og eksempler. [Visuell arbeidsflyt](skills/academic-skill/references/visuelle-arbeidsmater.md)

> Gjør metodenotatene mine om til et redigerbart flytskjema i draw.io. Vis hva som skjer når en kilde må sjekkes nærmere.

For klassediagrammer sjekker Academic Skill synlighet, metodesignaturer, abstraksjon og forskjellen på assosiasjon, aggregasjon og komposisjon. Python-verktøyet som følger med, kontrollerer modellen og lager PlantUML, Mermaid eller en redigerbar draw.io-fil. [UML-arbeidsflyt og eksempel](skills/academic-skill/references/uml-notasjon.md#generer-og-kontroller-diagrammet)

> Bruk `$academic-skill` til å lese dette klassediagrammet, sjekke multiplisiteten i begge retninger og tegne en rettet versjon i draw.io.

Du kan også installere hver prototype for seg. [Visuelle ferdigheter](labs/README.md)

## Spillutvikling

Bruk samme Academic Skill-kommando til å planlegge, bygge eller teste et eget spill. Skillen velger veiledning etter motor og oppgave, fra styring, nivåer, grafikk og lyd til lagring, flerspiller og utgivelse. Den dekker tolv motorer og rammeverk, blant annet Godot, Unity, Unreal Engine, Roblox og Phaser. [Spillveiledning](skills/academic-skill/references/spillutvikling/arbeidsflyt.md) · [Spillmotorer](skills/academic-skill/references/spillutvikling/motorer.md)

> Bruk `$academic-skill` til å bygge én spillbar bane i Godot-prosjektet mitt. Bruk de eksisterende kontrollene og sjekk at jeg kan starte på nytt etter et fall.

## Bygg filer til Claude

Bygg ZIP-filene fra de gjeldende kildefilene for å få med forskningsarbeid, fagpresentasjoner og LaTeX i Claude.

Kjør `python tools/build.py` fra prosjektmappen. Velg `dist/academic-skill.zip` i **Upload a skill** eller `dist/academic-skill-claude-plugin.zip` i **Upload a plugin**. Begge inneholder én ferdighet med alle arbeidsmåtene. Flytt de ferdige filene til en mappe ved siden av repoet før du pakker prosjektmappen i Windows. [Bygging og testing](README.md#build-and-validate) · [Utgivelse](docs/Release.md)
