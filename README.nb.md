<p align="center">
  <img src="assets/icon.png" alt="" width="88" />
</p>

<h1 align="center">Academic Skill</h1>

<p align="center">
  Jobb på språket ditt med kriteriene som gjelder for faget ditt.<br />
  Forskning, skolearbeid og redigerbare faglige filer fra én skill.
</p>

<p align="center">
  <a href="#installer">Installer</a> · <a href="#prøv-den">Prøv den</a> ·
  <a href="https://github.com/vestbytuva-ops/Academic-Skill/releases/latest">Siste utgivelse</a> ·
  <a href="README.md">English</a>
</p>

**Academic Skill** er en Agent Skill for elever, studenter og forskere. Bruk den til å spore en påstand tilbake til kilden, øve fra egne notater, bygge en PowerPoint med redigerbart diagram eller kompilere et LaTeX-manus. Prosjektet er i beta. [Nettside](https://academic-skill.netlify.app) · [Endringslogg](CHANGELOG.md)

## Installer

**5.0.0 er under utvikling.** Nedlastingslenkene nedenfor gir siste publiserte versjon. For å prøve det nye før utgivelse kan du [bygge pakkene](#bygg-og-test) fra denne revisjonen eller kjøre `npx skills add . --skill academic-skill -a codex --copy -y` i prosjektmappen.

Velg [academic-skill.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest/download/academic-skill.zip) når klienten ber deg laste opp en ferdighet.

Kjør fra prosjektmappen med Node.js og npm:

~~~sh
npx skills add https://github.com/vestbytuva-ops/Academic-Skill --skill academic-skill -a codex --copy -y
~~~

Åpne en ny Codex-økt og velg `$academic-skill`. Legg til `-g` for å installere for brukerkontoen din, eller kjør samme kommando på nytt for å oppdatere en kopiert installasjon.

<details>
<summary>Claude Code, Gemini CLI, OpenCode og andre CLI-er</summary>

Bytt ut `codex` etter `-a` med klientene du bruker, for eksempel `claude-code`, `gemini-cli`, `opencode`, `cursor`, `github-copilot` eller `kimi-code-cli`. Ved separat installasjon i Claude Code velger du `/academic-skill`. [Klientkommandoer og manuell innlasting](docs/Compatibility.md#install-in-several-cli-clients)

</details>

<details>
<summary>Claude-plugin for arbeidsområdet</summary>

I **Plugins → Upload a plugin** velger du [academic-skill-claude-plugin.zip](https://github.com/vestbytuva-ops/Academic-Skill/releases/latest/download/academic-skill-claude-plugin.zip).

</details>

<details>
<summary>ChatGPT Work og markedsplasser</summary>

Bruk repoets rotmanifest for GitHub-import i et ChatGPT Work-arbeidsområde som støtter det. Claude Code og Codex kan også installere fra markedsplassen `academic-tools`. [Markedsplasser og oppsett i Work](docs/Compatibility.md)

</details>

### Versjonsvarsel

Fra 5.0.0 kan klienter med Python og tillatt nettilgang varsle om en nyere stabil utgivelse når du bruker skillen. Eldre kopier må oppdateres manuelt én gang for å få funksjonen. Varselet vises høyst én gang per samtale. Et vellykket oppslag lagres i 24 timer. Ingen oppgavetekst eller stedsopplysninger sendes med, og ingen oppdatering installeres automatisk. Sett `ACADEMIC_SKILL_NO_UPDATE_CHECK=1` for å slå av kontrollen. [Slik fungerer versjonskontrollen](skills/academic-skill/references/updates.md)

## Prøv den

Når skillen er tilgjengelig i klienten din, kan du starte med **Academic-Skill**. Legger du til en oppgave, velger agenten de relevante arbeidsmåtene. Skriver du bare navnet, spør den hva du vil jobbe med. Når valget har noe å si for resultatet, stiller den ett kort spørsmål. Du kan også velge arbeidsmåte selv. [Slik velges arbeidsmåten](docs/Compatibility.md#use-one-skill-for-the-whole-task)

### Finn riktig læreplan

> Jeg skal se på en norskoppgave fra 10. trinn våren 2026. Svar på engelsk. Læreren ba meg sammenligne to dikt. Hvilket kompetansemål gjaldt da, og hva mangler i avsnittet mitt?

Skillen bruker fag, trinn, utdanningsprogram og skoleår fra oppgaven. Oppgitt bosted kan hjelpe, men en IB-elev i Oslo kan følge IBs vurderingskriterier. For norsk skole finner skillen [riktig læreplan hos Udir](skills/academic-skill/references/norsk-skole.md) uansett svarspråk. På universitetet er emnebeskrivelsen og de lokale kriteriene utgangspunktet.

[Oppslagslisten](skills/academic-skill/assets/curriculum.json) har 26 offisielle innganger. For andre systemer finner skillen ansvarlig myndighet eller eksamensorgan når den har nettilgang. Mangler en viktig detalj, kan den spørre om for eksempel provins eller program. Den trenger ingen adresse. Uten nett kan den vurdere arbeidet mot kravene du har delt. [Slik brukes kriteriene](skills/academic-skill/references/curriculum.md)

### Bruk Devin til en kodeoppgave

> Lag et oppdrag til Devin som tester endringen for komplette målepar med fiktive data. Vis meg oppdraget uten å sende det.

Du kan forhåndsvise oppdraget uten nett eller API-nøkkel. En økt kan koste penger. Kontroller oppgavetekst, kodelager, revisjon, tester og ACU-grense før du godkjenner innsending. Integrasjonen bruker `DEVIN_ORG_ID` og en hemmelig `DEVIN_API_KEY` i kjøremiljøet. Du kan også sjekke status på en økt. Hold elevtekster og nøkler utenfor oppdraget. [Eksempel og oppsett](skills/academic-skill/references/devin.md)

### Flere eksempler

> Sammenlign «9 av 14 fikk bedre karakterer» med rapport A1 i eksemplet. Vis hva tallet gjelder, og foreslå en setning som har dekning i kilden.

> Kontroller B og C i DOI-eksemplet lokalt. Hvilken oppføring er artikkelen, og hvilken er meldingen om tilbaketrekking?

> Disse to artiklene er fra samme kurs. Lag en litteraturmatrise som viser funnene, hvor de står og hva frafallet betyr for sammenligningen.

> Bruk den medfølgende `maalinger.csv` og vis hvorfor gjennomsnittlig endring per deltaker skiller seg fra forskjellen mellom kolonnenes gjennomsnitt.

> Lag en PowerPoint på seks lysbilder med funnene mine, et redigerbart diagram, kilder og talernotater.

> Les klassediagrammet mitt, sjekk multiplisiteten i begge ender og eksporter den rettede modellen til draw.io.

> Academic-Skill, bruk bare UML til å forklare denne forbindelsen.

[![Faglig lysbilde med redigerbart diagram ved siden av et kompilert LaTeX-manus](assets/readme/workflows.webp)](assets/readme/workflows.webp)

Forhåndsvisningen viser den medfølgende [PowerPoint-planen](skills/academic-skill/assets/fagpresentasjon.json) og [LaTeX-malen](skills/academic-skill/assets/latex/manuskript.tex). Begge bruker fiktive observasjoner.

## Hva kan du bruke den til?

| Arbeid | Dette kan du be Academic Skill om |
| --- | --- |
| Lære og skrive | Bryt ned kriteriene, øv med ett spørsmål om gangen og revider tekst med mening og egen stemme i behold. [Læring og eksamen](skills/academic-skill/references/laering-og-eksamen.md) · [Skriving](skills/academic-skill/references/skriving.md) |
| Velge og sammenligne litteratur | Importer CSL JSON fra Zotero, avstem treff, rapporter og studier, og undersøk hvorfor resultater spriker. [Litteraturutvalg](skills/academic-skill/references/litteraturutvalg.md) · [Litteraturmatrise](skills/academic-skill/references/litteraturmatrise.md) |
| Analysere data | Undersøk manglende svar, beregn endring per deltaker eller spor en tolkning tilbake til intervjuutdrag. [Kvantitativ analyse](skills/academic-skill/references/kvantitativ-analyse.md) · [Kvalitativ analyse](skills/academic-skill/references/kvalitativ-analyse.md) |
| Kontrollere et manus | Sjekk sitatnøkler og DOI-dubletter, spor påstander til tekststeder og følg opp kommentarer. [Referanseliste](skills/academic-skill/references/referanseliste.md) · [Forskningslogg](skills/academic-skill/references/forskningsarbeid.md) · [Fagfellesvar](skills/academic-skill/references/fagfellesvar.md) · [Sluttkontroll](skills/academic-skill/references/sluttkontroll.md) |
| Presentere | Lag redigerbare PowerPoint-lysbilder med diagram, kilder og notater. Bruk klikkstyrt innfading, Wipe eller Morph. [Fagpresentasjoner](skills/academic-skill/references/fagpresentasjon.md) · [Animasjon](skills/academic-skill/references/powerpoint-design.md) |
| Lage dokumenter | Bruk én datatabell til rapporter i Word, Excel og PDF, eller bygg et lokalt LaTeX-manus med BibTeX. [Datarapporter](skills/academic-skill/references/datarapporter.md) · [Utskrift](skills/academic-skill/references/pdf-og-utskrift.md) · [LaTeX](skills/academic-skill/references/latex-manuskript.md) |
| Tegne og modellere | Lag pikselkunst og draw.io-diagrammer, og kontroller eller eksporter UML-klassediagrammer til PlantUML, Mermaid eller draw.io. [Visuelle arbeidsmåter](skills/academic-skill/references/visuelle-arbeidsmater.md) · [UML](skills/academic-skill/references/uml-notasjon.md) |
| Kode og utvikle spill | Forenkle hardkodede verdier, lag en spillbar prototype og test en mekanikk i for eksempel Pygame eller Godot. [Enkel programmering](skills/academic-skill/references/enkel-programmering.md) · [Spillutvikling](skills/academic-skill/references/spillutvikling/arbeidsflyt.md) |

Den samme [skill-filen](skills/academic-skill/SKILL.md) finner veiledningen for oppgaven. Se [klientoversikten](docs/Compatibility.md) for avhengigheter ved filleveranser og muligheter i klienter med teksttilgang.

## Prøv kildekontrollen uten nett

I [rapport A1](skills/academic-skill/assets/ordliste-A1.txt) oppga 9 av 14 at de hadde brukt ordlisten siste uke. Karakterer er ikke omtalt. [Sitatkontrollen](skills/academic-skill/references/kildebelegg.md) kan varsle hvis «9 av 14» blir til «14 av 14». Du må fortsatt lese hva tallet gjelder. For en PDF med tekstlag kan du også sjekke hvilken side sitatet står på.

I [DOI-eksemplet](skills/academic-skill/references/doi-kontroll.md) har B feil tittel i litteraturlista. C er meldingen om B. Du kan prøve begge kontrollene med [kommandoene i klientveiledningen](docs/Compatibility.md#try-the-research-commands-locally). Oppslag hos Crossref og OpenAlex er valgfrie og må bestilles særskilt.

## Sjekk innleveringen og litteraturlista

Velg språk for referanselisten uavhengig av referansestil. Du kan bruke [ni språkvarianter](skills/academic-skill/references/referansestiler.md) og velge A4 eller Letter for Word-listen.

> Sammenlign de to utkastene i `assets/innlevering` mot de samme kravene. Sluttet virkelig fire studenter å bruke ordlisten?

[Innleveringskontrollen](skills/academic-skill/references/innleveringskontroll.md) teller 55 ord i første utkast og 94 i det reviderte. Første utkast viser til feil tabell. Det viktigste problemet oppdager du ved å lese drøftingen. Bare åtte av de opprinnelige fjorten svarte ved oppfølgingen. Tallene alene sier ikke hvem som endret vaner.

> Bruk manuset og kildene i `assets/referansestil`. Forklar hvorfor 2024b kommer før 2024a i teksten, og lag en redigerbar litteraturliste i en ny Word-fil etter APA 7.

Prøv [APA 7, Cite Them Right Harvard, IEEE eller Vancouver](skills/academic-skill/references/referansestiler.md). [Kommandoene i klientveiledningen](docs/Compatibility.md#review-a-submission-and-export-references) viser hvordan du sjekker utkastet, ser henvisningene og lager Word-filen. Begge pakkene inneholder fire stilfiler fra [Citation Style Language](https://citationstyles.org/) under [CC BY-SA 3.0](skills/academic-skill/assets/csl/ATTRIBUTION.md).

## Fra estimater til figur

> Lag en redigerbar figur av forskjellen mellom gruppene. Vis intervallgrensene og skriv en kort alternativ tekst.

[![Fiktive forskjeller i leseskår. Størst forskjell etter åtte uker, 1,8 poeng med 95 % konfidensintervall fra 0,9 til 3,4.](assets/readme/intervallfigur.svg)](assets/readme/intervallfigur.svg)

Figuren bruker [fiktive estimater og intervallgrenser](skills/academic-skill/assets/intervallfigur.json). Du kan redigere tekst og grafikk i SVG-filen. [Slik lager og kontrollerer du figuren](skills/academic-skill/references/forskningsfigurer.md)

## Bygg og test

Fra en lokal kopi med Python 3.10 eller nyere:

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
~~~

Opplastingspakkene ligger i `dist/`. Kjør `python tools/smoke_install.py` for å teste prosjekt- og brukerinstallasjon i sju CLI-klienter. [Pakkeveiledning](docs/Release.md) · [Testresultater](docs/Validation.md) · [Kilderegister](docs/Kilderegister.md)
