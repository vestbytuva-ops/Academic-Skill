<p align="center">
  <img src="assets/icon.png" alt="Academic Skill" width="68" />
</p>

<h1 align="center">Academic Skill</h1>

<p align="center">
  <strong>Sjekk en påstand mot kildene. Forbedre argumentet. Presenter det du har dekning for.</strong><br />
  Én ferdighet for elever, studenter, lærere og forskere. Velg faget, læreplanen og språket du vil bruke.
</p>

<p align="center">
  <a href="#installer">Installer</a>&nbsp;· <a href="#prøv-den">Prøv den</a>&nbsp;·
  <a href="#bedre-faglige-svar">Faglige svar</a>&nbsp;· <a href="#dybdesøk">Dybdesøk</a>&nbsp;·
  <a href="docs/Practice.md">Øving</a>&nbsp;· <a href="docs/Slide-checks.md">PowerPoint</a>&nbsp;·
  <a href="#finn-riktig-læreplan">Læreplaner</a>&nbsp;·
  <a href="docs/Validation.md">Testresultater</a>&nbsp;· <a href="README.md">English</a>
</p>

## Hva husker studenter etter å ha sett en forelesning i dobbel hastighet?

En uke senere svarte gruppen som så forelesningene i dobbel hastighet, riktig på **53 %** av spørsmålene. Ved normal hastighet var gjennomsnittet **59 %**. Kan vi da si at de to hastighetene gir like godt resultat? Det har ikke undersøkelsen påvist. [Les tabell 2 og avsnitt 3.2.2](https://castel.psych.ucla.edu/wp-content/uploads/sites/111/2021/11/ACP-Lecture-Speed-Murphy-2021-in-press.pdf#page=4)

<p align="center">
  <a href="assets/readme/evidence-chart.png"><img src="assets/readme/evidence-chart.png" width="620" alt="PowerPoint-diagram med gjennomsnittlig andel rette svar etter én uke. Ved 1, 1,5, 2 og 2,5 ganger normal hastighet var andelene henholdsvis 59, 54, 53 og 50 prosent." /></a>
</p>

[Følg søket](skills/academic-skill/references/research-search.md) · [Les kildeloggen](skills/academic-skill/assets/research/web-ledger.json) · [Lag de seks lysbildene](skills/academic-skill/references/fagpresentasjon.md) · [Se overgangen](docs/Morph.md)

## Installer

**Beta · Utviklingsutgave.** Eksemplene på faglige svar, søk, øving og presentasjoner er nye siden [v5.0.0](https://github.com/vestbytuva-ops/Academic-Skill/releases/tag/v5.0.0). Den utgivelsen har bare kildekodearkiver. Bruk denne revisjonen for å prøve endringene. Versjonsfilen viser fortsatt `5.0.0`. [Endringslogg](CHANGELOG.md) · [Nettside](https://academic-skill.netlify.app)

**For opplasting** kan du bygge begge pakkene med standardbiblioteket i Python 3.10 eller nyere. Kjør fra roten av en gjennomgått prosjektkopi.

```sh
python tools/build.py
python tools/build.py --check
```

| I denne opplastingsdialogen | Velg denne filen |
| --- | --- |
| Upload a skill | `dist/academic-skill.zip` |
| Plugins → Upload a plugin | `dist/academic-skill-claude-plugin.zip` |

Kildekodearkivet fra GitHub inneholder hele prosjektet. Pakk det ut før du bygger. [Slik er opplastingspakkene satt sammen](docs/Release.md#build-the-uploads)

**I Codex** kan du installere fra denne mappen med Node.js og npm. Se gjennom installasjonsverktøyet før du kjører det.

```sh
npx skills@1.9.0 add . --skill academic-skill -a codex --copy -y
```

Åpne en ny Codex-økt og velg `$academic-skill`. Legg til `-g` for å installere for brukerkontoen din. Kjør kommandoen igjen for å oppdatere kopien. For å bruke standardgrenen bytter du ut `.` med `https://github.com/vestbytuva-ops/Academic-Skill`.

<details>
<summary>Andre klienter, markedsplasser og versjonsvarsel</summary>

Bytt ut `codex` etter `-a` med `claude-code`, `gemini-cli`, `opencode`, `cursor`, `github-copilot` eller `kimi-code-cli`. Ved separat installasjon i Claude Code velger du `/academic-skill`. I ChatGPT Work kan du bruke rotmanifestet for GitHub-import når arbeidsområdet støtter det. Se [klientkommandoer, manuell innlasting og markedsplassen academic-tools](docs/Compatibility.md).

Med Python og tillatt nettilgang kan [versjonskontrollen](skills/academic-skill/references/updates.md) varsle om nyere stabile utgivelser én gang per samtale. Et vellykket oppslag lagres i 24 timer. Kontrollen sender ikke oppgavetekst eller stedsopplysninger og installerer ingenting. Sett `ACADEMIC_SKILL_NO_UPDATE_CHECK=1` for å slå den av. Kopier fra før 5.0.0 trenger én manuell oppdatering for å få funksjonen.

</details>

## Prøv den

Skriv **Academic-Skill** og beskriv oppgaven. Den samme [inngangen](skills/academic-skill/SKILL.md) finner veiledningene som passer. Du kan velge én arbeidsmåte eller kombinere flere. Skriver du bare navnet, spør agenten hva du vil jobbe med.

### Bedre faglige svar

> Jeg skrev at flere svarte, og at studieveiledningen derfor ga bedre læring. Læreren vil at jeg skal tolke tallene og vurdere en annen forklaring. Hva bør jeg endre?

**Et forslag til omskriving** av det fiktive eksemplet

> Svarprosenten steg fra 30 av 60 (50 %) til 20 av 30 (omtrent 67 %), selv om ti færre svarte. Færre fikk invitasjon i juli. Det kan også hende at de som valgte å svare, var mer motiverte. For å undersøke læring kan vi trekke lodd om hvem som får veiledningen, og gi begge gruppene samme prøve.

[Utkastet](skills/academic-skill/assets/reasoning/pilot-before.md) blandet antall svar, svarprosent og læring. [Revisjonen](skills/academic-skill/assets/reasoning/pilot-after.md) skiller dem. [Veiledningen om vurderingskriterier](skills/academic-skill/references/high-achievement.md) viser også hvordan du kan kontrollere en diktanalyse, et bevis eller et svar i et internasjonalt fag. Den lover ingen karakter.

### Dybdesøk

> Bør jeg ta notater for hånd hvis jeg har en begrepsprøve rett etter forelesningen og ikke får tid til å repetere? Undersøk originalforsøket, replikasjonene og det sterkeste argumentet mot rådet ditt.

[Eksempelsvaret](skills/academic-skill/assets/research/notes-report.md) bygger på åtte runder med undersøkelser. Ett forsøk talte for håndskrift. I en replikasjon fikk studentene i snitt **70 % riktig med håndskrift og 74 % med tastatur** på begrepsspørsmålene. Usikkerheten var for stor til å anbefale et bytte på det grunnlaget. To oversiktsartikler bygde på minst seks av de samme forsøkene. Ett resultat pekte i motsatt retning i originalstudien og oversiktsartikkelen.

Prøv deretter **«Fortsett med de to oversiktsartiklene. Hvilke forsøk oppfyller alle tre vilkårene?»** Agenten kan bruke [søkeloggen](skills/academic-skill/assets/research/notes-ledger.json), lete etter motbevis og vise hva som endret seg. Nye søk krever tilgang til søkeverktøy i klienten. Du kan kontrollere loggen lokalt uten nett.

[Følg hvilke kilder en artikkel viser til, og hvem som siterer den](skills/academic-skill/assets/research/notes-report.md#reproducible-index-follow-up-31-december-2026). Fem søk i Crossref og Europe PMC ga 18 treff og 14 nye spor. Konklusjonen ble den samme. Du kan gjenta kontrollen uten nett. Nye oppslag krever tillatelse og søkeord som kan deles offentlig.

[Slik fungerer dybdesøk](skills/academic-skill/references/deep-research.md) · [Prøv eksemplet lokalt](docs/Compatibility.md#inspect-a-deep-research-trail)

### Undersøk en påstand

> Gir dobbel hastighet alltid like god forståelse? Finn forsøket bak nyhetssaken, let etter motstridende funn og vis hvilke studier som overlapper.

[Søkeeksemplet](skills/academic-skill/references/research-search.md) følger et forsøk inn i en metaanalyse og videre til åpne data. Rad E24 gjelder prøven rett etter forelesningen. Lysbildet over viser resultatet én uke senere. Skillet er avgjørende. Du kan lage søkestrenger for Google, Scholar og PubMed uten nett. Selve søket krever tilgang til tjenesten. Før bare opp søk du har gjort og kilder du har lest.

### Sjekk en tidskode

> Bruk tekstsporet fra seminaret. Når omtaler forskeren karakterer? Kan vi si at karakterene ble bedre?

I [det fiktive norske tekstsporet](skills/academic-skill/assets/research/seminar.vtt) kommer presiseringen ved 00:07.250 og igjen ved 00:15.000. [Videoveiledningen](skills/academic-skill/references/video-research.md) viser hvordan du kan avgrense et sitat og sammenligne to utgaver. Bruk WebVTT- eller SubRip-filer du har rett til å undersøke. Et treff i teksten kan ikke alene bekrefte stemme, identitet eller det som vises på skjermen. Hold private tekstspor utenfor offentlige søk.

### Presenter funnet

> Lag seks lysbilder. La publikum vurdere 53 % før de ser sammenligningen. Behold diagrammet redigerbart og gi meg også en statisk kopi.

[Eksempelplanen](skills/academic-skill/assets/research/evidence-talk.json) gir et redigerbart diagram, talernotater, et kort sitat og en klikkbar referanse. Standardvalget er uten bevegelse. [Morph eller Fade](docs/Morph.md) kan rette oppmerksomheten mot sammenligningen. Eksemplet er gjengitt i PowerPoint for Windows. Sjekk avspillingen i programmet du skal bruke.

I en **fiktiv studie** brukte 24 personer i snitt 1,5 minutter kortere tid på oppgave B. Rutene var ikke like lange. For å undersøke effekten av øving kan vi velge like lange og like vanskelige ruter og variere mengden øving før en felles prøve.

<p align="center">
  <a href="docs/slides/slide-07.png"><img src="docs/slides/slide-07.png" width="740" alt="To forslag til undersøkelser. Bruk like lange og like vanskelige ruter, og varier mengden øving før en felles prøve." /></a>
</p>

[Redigerbar PPTX uten bevegelse](docs/slides/route-study.pptx) · [Objekt-Morph](docs/slides/route-morph.pptx) · [Toning](docs/slides/route-fade.pptx) · [Se alle ni lysbildene og hva som er testet](docs/Slide-checks.md)

### Øv med det samme materialet

> Still meg ett spørsmål om [antall svar](docs/slides/slide-06.png) og vent. Hvis jeg får riktig brøk, sjekk hvorfor jeg valgte den nevneren.

[Øvingseksemplet](docs/Practice.md) bruker de samme tallene i et oppgaveark, en separat fasit og fire kontrollerte øvingskort. Ett spørsmål står ubesvart. Den valgfrie repetisjonsplanen skiller mellom selvstendige forsøk, hjelp og oppgaver du ennå ikke har prøvd. Du velger hva du vil lagre.

### Finn riktig læreplan

> Jeg skal se på en norskoppgave fra 10. trinn våren 2026. Svar på engelsk. Læreren ba meg sammenligne to dikt. Hvilket kompetansemål gjaldt da, og hva mangler i avsnittet mitt?

Skillen bruker fag, trinn, utdanningsprogram og skoleår fra oppgaven. Oppgitt bosted kan hjelpe, men en IB-elev i Oslo kan følge IBs vurderingskriterier. For norsk skole finner skillen [riktig læreplan hos Udir](skills/academic-skill/references/norsk-skole.md) uansett svarspråk. På universitetet er emnebeskrivelsen og de lokale kriteriene utgangspunktet.

[Oppslagslisten](skills/academic-skill/assets/curriculum.json) har 26 offisielle innganger. For andre systemer finner skillen ansvarlig myndighet eller eksamensorgan når den har nettilgang. Mangler en viktig detalj, kan den spørre om for eksempel provins eller program. Den trenger ingen adresse. Uten nett kan den vurdere arbeidet mot kravene du har delt. [Slik brukes kriteriene](skills/academic-skill/references/curriculum.md)

### Bruk Devin til en kodeoppgave

> Lag et oppdrag til Devin som tester endringen for komplette målepar med fiktive data. Vis meg oppdraget uten å sende det.

Du kan forhåndsvise oppdraget uten nett eller API-nøkkel. En økt kan koste penger. Kontroller oppgavetekst, kodelager, revisjon, tester og ACU-grense før du godkjenner innsending. Integrasjonen bruker `DEVIN_ORG_ID` og en hemmelig `DEVIN_API_KEY` i kjøremiljøet. Du kan også sjekke status på en økt. Hold elevtekster og nøkler utenfor oppdraget. [Eksempel og oppsett](skills/academic-skill/references/devin.md)

<details>
<summary>Flere eksempler og en forhåndsvisning av LaTeX</summary>

> Sammenlign «9 av 14 fikk bedre karakterer» med rapport A1 i eksemplet. Vis hva tallet gjelder, og foreslå en setning som har dekning i kilden.

> Kontroller B og C i DOI-eksemplet lokalt. Hvilken oppføring er artikkelen, og hvilken er meldingen om tilbaketrekking?

> Disse to artiklene er fra samme kurs. Lag en litteraturmatrise som viser funnene, hvor de står og hva frafallet betyr for sammenligningen.

> Bruk den medfølgende `maalinger.csv` og vis hvorfor gjennomsnittlig endring per deltaker skiller seg fra forskjellen mellom kolonnenes gjennomsnitt.

> Lag en PowerPoint på seks lysbilder med funnene mine, et redigerbart diagram, kilder og talernotater.

> Les klassediagrammet mitt, sjekk multiplisiteten i begge ender og eksporter den rettede modellen til draw.io.

> Academic-Skill, bruk bare UML til å forklare denne forbindelsen.

[![Faglig lysbilde med redigerbart diagram ved siden av et kompilert LaTeX-manus](assets/readme/workflows.webp)](assets/readme/workflows.webp)

Forhåndsvisningen viser den medfølgende [PowerPoint-planen](skills/academic-skill/assets/fagpresentasjon.json) og [LaTeX-malen](skills/academic-skill/assets/latex/manuskript.tex). Begge bruker fiktive observasjoner.

</details>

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

For [skannede sider og sammensatte tabeller](skills/academic-skill/references/kildebelegg.md) må du se utsnittet i sammenheng med originalsiden. I [Windows-testen](docs/Validation.md#visual-evidence-trial-31-december-2026) endret tekstgjenkjenningen et minustegn, og tekstuttrekket blandet to spalter.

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

## Hva viser testene?

To Codex-økter på Windows løste de samme 12 oppgavene, én med skillen og én uten. Begge oppfylte **31 av 31 vurderte kriterier**. Denne testen viste ingen poengfordel. Vi fant og rettet en rapportfeil ved manglende verdier og en kontroll som overså en gyldig regnearkformel. [Les svarene, vurderingsgrunnlaget og klientoversikten](docs/Outcomes.md).

## Bygg og test

Bruk et eget prosjektmiljø med Python 3.10 eller nyere. Installer Pandoc med citeproc for å få med alle testene av konvertering og referanser.

~~~sh
python -m pip install -r requirements-dev.txt
python tools/build.py
python -m unittest discover -s tests
python tools/build.py --check
~~~

Opplastingspakkene ligger i `dist/`. Se gjennom den versjonslåste npm-installasjonen før du kjører `python tools/smoke_install.py` for å teste prosjekt- og brukerinstallasjon i sju CLI-klienter. [Pakkeveiledning](docs/Release.md) · [Testresultater](docs/Validation.md) · [Kilderegister](docs/Kilderegister.md)
