# Endringslogg

## Under utvikling · 4.9.0

- Sammenlign utkast og revisjon mot [oppgavekrav og ordgrenser](skills/academic-skill/references/innleveringskontroll.md). Finn uferdig tekst, avvik i figur- og tabellhenvisninger og sitater som må kontrolleres på nytt. Prøv det fiktive [utkastet](skills/academic-skill/assets/innlevering/utkast.md) og [revisjonen](skills/academic-skill/assets/innlevering/revidert.md) med samme krav.
- Se etter kommentarer og sporede endringer i Word. Ved anonym innlevering kan du lete etter utvalgte identitetsopplysninger i tekst, dokumentegenskaper, topptekst og noter. Verktøyet viser hvor du bør se. Du må selv vurdere anonymiteten i den ferdige fila.
- Kontroller [APA 7, Cite Them Right Harvard, IEEE og NLM/Vancouver](skills/academic-skill/references/referansestiler.md) lokalt med CSL JSON. Se hvordan henvisningene følger manuset, og lag en ny redigerbar Word-liste. Forhåndsvisning og direkte lesing av Markdown krever Pandoc. Word-eksport trenger også `python-docx` fra versjon 1.2.
- Se [seks gjennomgåtte GitHub-prosjekter og kilder til stilene](docs/Kilderegister.md#20-innlevering-og-referansestil-på-github-20-desember-2026), [eksemplene på engelsk](docs/Compatibility.md#review-a-submission-and-export-references) og [testresultatene](docs/Validation.md#submission-and-references-20-december-2026).
- Kontroller [sitater, tall og sidetall](skills/academic-skill/references/kildebelegg.md) mot oppgitte tekstfiler og PDF-er. Forskningsloggen viser hva som er lest, hvor sitatene finnes og hvilke sider som mangler lesbar tekst. PDF krever `pypdf`. Skannede sider må kontrolleres separat.
- Finn blant annet endret nevner, fortegn, måleenhet og rekkefølge på målinger. Prøv [de to rapportutdragene](skills/academic-skill/assets/ordlistebelegg.json) for å se forskjellen på riktig tall og riktig tolkning.
- Sammenlign [DOI, tittel, år og forfattere](skills/academic-skill/references/doi-kontroll.md) med lokale registerfiler. Skill en artikkel fra rettelsen eller tilbaketrekkingsmeldingen som gjelder den. Nettoppslag i Crossref og OpenAlex krever et uttrykkelig valg.
- Se [øvelsene som kan kjøres uten nett](docs/Compatibility.md#try-the-research-commands-locally), [åtte gjennomgåtte GitHub-prosjekter](docs/Kilderegister.md#18-kildekontroll-og-referansedata-på-github-19-desember-2026) og [testresultatene](docs/Validation.md).

## 16. desember 2026 · 4.8.0

[Utgivelsesnotater på norsk](docs/releases/v4.8.0.md#norsk) · [Release notes in English](docs/releases/v4.8.0.md#english)

- Importer CSL JSON fra blant annet Zotero. Behold søkehistorikk og vurder mulige dubletter før du teller treff, fulltekster og studier. [Litteratursøk og utvalg](skills/academic-skill/references/litteraturutvalg.md)
- Sammenlign resultater i en [litteraturmatrise](skills/academic-skill/references/litteraturmatrise.md). Kontroller forskningsloggen mot utvalget med `--selection` og finn manglende eller ubrukte rapporter.
- Sjekk [referanselista](skills/academic-skill/references/referanseliste.md) for gjentatte ID-er og DOI-er. Bruk en Pandoc-eksport for å avstemme henvisninger begge veier.
- Oppsummer CSV-filer lokalt, kontroller manglende målinger og beregn endring for komplette par. Lag intervjuguider og spor temaer tilbake til tekststeder og moteksempler. [Kvantitativ analyse](skills/academic-skill/references/kvantitativ-analyse.md) · [Kvalitativ analyse](skills/academic-skill/references/kvalitativ-analyse.md)
- Lag [redigerbare intervallfigurer i SVG](skills/academic-skill/references/forskningsfigurer.md) med etiketter, grenser og kilde. [Se et fiktivt eksempel](assets/readme/intervallfigur.svg).
- Knytt hvert [fagfellesvar](skills/academic-skill/references/fagfellesvar.md) til en beslutning og et kontrollerbart sted i manuset. [Sluttkontrollen](skills/academic-skill/references/sluttkontroll.md) skiller manglende oppfyllelse fra manglende tilgang.
- Tilpass [eksamensøving](skills/academic-skill/references/laering-og-eksamen.md) til tilgjengelig tid, tidligere hint og rettelser i fasiten. [Norsk skole](skills/academic-skill/references/norsk-skole.md) viser til NOR01-08 og ber om kontroll av riktig skoleår og utdanningsprogram.
- Fjern ChatGPTs sporingsparameter fra kildelenker i svar og dokumenter. Oppgi en kopierbar nettadresse i ChatGPT-svar med søkekilder. [Rene kildelenker](skills/academic-skill/references/arbeidsgrunnlag.md#skriv-rene-kildelenker)
- Se vurderingene av [elleve prosjekter på GitHub](docs/Kilderegister.md) og de utvidede [testene](docs/Validation.md) for begge installasjonspakkene.

## 6. desember 2026 · 4.7.2

- Rapporter beholder en eksisterende fil med samme navn. Bruk `--overwrite` for å erstatte én rapportfil. [Datarapporter](skills/academic-skill/references/datarapporter.md)
- Lange tekstblokker fordeles over flere lysbilder. Fortsettelseslysbildene viser kildene til teksten. [Fagpresentasjoner](skills/academic-skill/references/fagpresentasjon.md)

## 4. desember 2026 · 4.7.1

- Én inngang for alle arbeidsmåtene. Academic Skill velger og kombinerer veiledning ut fra oppgaven.
- Når brukeren starter uten en tydelig oppgave, spør skillen hva de vil jobbe med. Når valget påvirker leveransen, stiller den ett kort spørsmål.
- Brukeren kan velge en bestemt arbeidsmåte eller be om et forslag og godkjenne det før arbeidet starter. [Bruk én skill for hele oppgaven](docs/Compatibility.md#use-one-skill-for-the-whole-task)

## 4. desember 2026 · 4.7.0

- La til forskningslogg for søk, påstander, leste tekststeder og avklaringer i faglig revisjon. [Forskningsarbeid](skills/academic-skill/references/forskningsarbeid.md)
- La til faglige PowerPoint-presentasjoner med redigerbare diagrammer, kilder og talernotater. [Fagpresentasjoner](skills/academic-skill/references/fagpresentasjon.md)
- La til lokal LaTeX-bygging og en flerdelt manusmal med BibTeX. [LaTeX-manuskript](skills/academic-skill/references/latex-manuskript.md)
- La til datarapporter fra samme tallgrunnlag i Word, Excel og PDF. Excel-diagrammer beholder tekstetiketter som `001` og henter dem fra cellene. [Rapportgeneratoren](skills/academic-skill/references/datarapporter.md)
- La til en utskriftsstil for rapporter og arbeidsark med tydelige sideskift, lesbarhet i gråtoner og plass til håndskrift. [PDF og utskrift](skills/academic-skill/references/pdf-og-utskrift.md)
- La til redigerbare Fade- og Wipe-animasjoner, Morph med Fade-reserve og veiledning for lesbar kode med mindre hardkoding. [PowerPoint-animasjon](skills/academic-skill/references/powerpoint-design.md) · [Enkel programmering](skills/academic-skill/references/enkel-programmering.md)
- Utvidet UML-arbeidsflyten for lesing, tegning og kontroll av klassediagrammer. Den dekker synlighet, signaturer, abstrakte klasser, arv, assosiasjon, aggregasjon, komposisjon og multiplisitet ved begge ender. [UML-veiledning](skills/academic-skill/references/uml-notasjon.md)
- La til modellkontroll og redigerbar eksport fra samme JSON-modell til PlantUML, Mermaid og draw.io i begge installasjonspakkene.
- Utvidet installasjonstesten til sju CLI-klienter med samme `academic-skill`-oppføring. [Kompatibilitet](docs/Compatibility.md#install-in-several-cli-clients)
- Oppdaterte README på engelsk og norsk med kortere oppsett, prøveoppgaver og forhåndsvisninger fra de medfølgende eksemplene. [English README](README.md) · [Norsk README](README.nb.md)

## 27. november 2026 · 4.6.0

- La til spillutvikling i `academic-skill`. Egen veiledning dekker motorvalg, mekanikk, sjangre, grafikk, lyd, spillsystemer, prototyping og utgivelse. [Spillutvikling](skills/academic-skill/references/spillutvikling/arbeidsflyt.md)
- Installer og bygg referanser fra undermapper. Spillveiledningen og opphavsmerknaden følger med både i enkelt-skill-pakken og Claude-pluginpakken. [Pakkene](docs/Release.md)

## 27. november 2026 · 4.5.1

- La til pikselkunst, redigerbare draw.io-diagrammer og UML som arbeidsmåter i `academic-skill`. Samme kommando gir tilgang til verktøy og eksempler i standardinstallasjonen og begge Claude-pakkene. [Visuelle arbeidsmåter](skills/academic-skill/references/visuelle-arbeidsmater.md)
- Bygget synkroniserer verktøyene fra de tre prototypene, som fortsatt kan installeres hver for seg. [Visuelle ferdigheter](labs/README.md)

## 23. november 2026 · 4.0.0

- Én installasjon av `academic-skill` gir tilgang til elleve integrerte arbeidsmåter. Tidligere spesialistkommandoer er innlemmet i [rutingtabellen](skills/academic-skill/SKILL.md). Unike eksempler og arbeidsregler fra deres inngangsfiler er flyttet til fagreferansene. Fjerningen av de elleve separate oppføringene er en brytende endring fra 3.1.0.
- Bygget lager en enkelt-skill-ZIP og en Claude-plugin-ZIP. Arkivene flyttes ut av prosjektmappen ved deling. Git lagrer kildene, slik at en ny kilde-ZIP fra GitHub er fri for pakkede arkiver. Codex kan installere fra mappestrukturen. [Utgivelse](docs/Release.md)
- De opprinnelige skrive-, kilde-, lærings- og presentasjonsoppgavene brukes videre til å teste ruting inne i samme skill. [Testoppsett](docs/Validation.md)

## 23. november 2026 · 3.1.0

- La til en opplastingspakke for Claude med de tolv ferdighetene, Claude-manifestet og ingen innebygde ZIP-filer.

- Alle tolv visningsnavn begynner med «Academic». De publiserte kommandoene og filstiene er beholdt. Hovedskillen peker til hver av de elleve arbeidsmåtene og kombinerer dem når oppgaven krever det.
- Ved sammenligning av studier knyttes funn til versjonen som faktisk ble lest. Manglende svar vises i rapporten. Språkvask og kritikk kontrollerer målte resultater mot belegget og skiller prosjektmål fra oppnådde resultater. [Kilder og gjenbruksvalg](docs/Kilderegister.md)

## November 2026 · 3.0.0 · Samling for flere agenter

- Gjeninnførte alle elleve spesialistene som selvstendige skills. Hovedskillen kan fortsatt brukes alene og kombinerer arbeidsmåter.
- Flyttet kilden fra den tidligere Claude-mappen til `skills/`. Beholdt evaloppgavene, fagreferansene og den norske uttrykkskontrollen. Samlet språk, personvern, arbeidsform og kildebruk i ett felles arbeidsgrunnlag. La til konkrete eksempler for VG1, VG2 og VG3.
- Det stabile navnet `humanizer` vises som **Academic Copyediting**. Veiledningen handler om språkvask med mening, sitater og forbehold i behold.
- La til det portable OpenAI-manifestet, klientmetadata og markedsplassfiler for Codex og Claude Code. Byggingen gir en plugin med alle tolv, en hovedpakke og elleve enkeltpakker. Hver enkeltpakke har ressursene den trenger.
- Erstattet testkravet om én Claude-skill med kontroll av alle navn, YAML, relative filstier, offisielt skjema, pakkefiler og installasjoner. Beholdt alle de 17 eksisterende testene for uttrykkskontrollen.
- La til installasjon og feilsøking på begge språk, evaloppgaver for alle tolv og krav til kataloginnsending. Den gamle Claude-utgaven og de tidligere resultatene er dokumentert nedenfor. [Testresultater for samlingen](docs/Validation.md) · [Plattformer](docs/Compatibility.md)

## 22. november 2026 · Academic Skill for Claude

Omarbeidet fra revisjon `3992ac0`.

### 1. Engelsk og norsk

- La til [engelsk akademisk skriving](skills/academic-skill/references/english.md) med sjangerbegreper, APA, MLA, Chicago og Harvard, samt eksempler på falske venner, artikler, preposisjoner og ordrette formuleringer.
- Flyttet læreplan, norske skolesjangre og oppslag i NDLA, Udir og Ordbøkene til [norsk skole](skills/academic-skill/references/norsk-skole.md). Hovedfilen gir språkreglene. Leseruten for norsk skole krever en norskspråklig bestilling om norsk grunnskole, videregående eller læreplan.
- La inn eksempler på begge språk i README. Sitater beholdes på originalspråket, også når oppgaven og kildene er på ulike språk.

### 2. Claude-pakking

- Flyttet skillen til `.claude/skills/academic-skill/` og fjernet de tolv klientspesifikke metadatafilene. Fjernet de elleve separate installasjonsvalgene og det tilhørende samlingsarkivet.
- Samlet de to README-ene og de to startguidene i én README med norsk først. Fjernet de gamle installasjonsinstruksjonene og kommandoene. Claude.ai-veiledningen viser aktivering under Innstillinger → Funksjoner og opplasting under Tilpass → Skills. [Installasjonsveiledningen for Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- Oppdaterte arkitekturnotatet til den nye mappestrukturen. Markerte pilotens testresultater som historiske og beholdt prøveoppgaver, prøvesvar og kilderegister. Git-lenkene til gamle undersøkte filer peker til faste revisjoner.

### 3. Arbeidsmåter og utløsning

[Hovedfilen](skills/academic-skill/SKILL.md) velger språk, veiledning, forslag eller produksjon og åpner relevante referanser. Beskrivelsen bruker konkrete triggere på begge språk og avgrenser generell koding, småprat og forretningstekst. Den ligger under 200 tegn for å passe den dokumenterte grensen ved opplasting til Claude.ai. [Krav til metadata](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)

| Tidligere innhold | Hvor arbeidsmåten ligger nå |
| --- | --- |
| Oppgaveforståelse, kriterier og faglig avgrensning | `oppgaveforstaelse.md` |
| Disposisjon, analyse, drøfting og faglig revisjon | `skriving.md` |
| Språkvask og bevaring av mening | `sprakvask.md` |
| Kritikk, lærerrespons og fagfellevurdering | `kritikk.md` |
| Forskningsveiledning, metode, analyse og kildekontroll | `kildekontroll.md` |
| Læringsveiledning og eksamensøving | `laering-og-eksamen.md` |
| Presentasjoner og Office-materiale fra samme tidligere referanse | `presentasjoner.md` og `office-filer.md` |
| Faglig sluttkontroll og kontroll av valgte ordrette uttrykk | `sluttkontroll.md` |
| Personlig stil og styring av arbeidsprofilen | `personlig-stemme.md` |

Samlet gjentatte regler om kildegrunnlag, tekst i vedlegg og personvern i hovedfilen. Beholdt påstandsvise merkelapper, kontroll av faktisk belegg og synlig usikkerhet. Forkortet det lange JSON-eksemplet for stilprofil til et teksteksempel med samme felt. Tok ut den gamle planen om et varig profillager, i tråd med at profilen gjelder den aktuelle oppgaven.

### 4. Språkvask

Ga arbeidsmåten navnet språkvask på norsk og copyediting på engelsk. Samlet formålet, avgrensningen mot omgåelse av KI-detektorer og oppgavens regler for bruk og opplysning om KI i hovedfilen. Beholdt skillet mellom språkvask og faglig korrigering. I språkgjennomgangen byttet jeg blant annet «Runtime og verktøy» til «Kjøring og verktøy» og «Skjelne mellom» til «Skill mellom».

### 5. Tekstkontroll

Flyttet `sjekk_uttrykk.py` byte for byte og tilpasset teststien. De eksisterende 17 testene omfatter allerede æ, ø, å, kommatall og forskjellen mellom «2,9 mg» og «29 mg». Sluttkontrollen beskriver inndata, Claude-stiene, `BESTÅTT`, `FEIL` og avslutningskodene 0, 1 og 2. Den manuelle reserven teller de samme bokstavelige strengene, gjør kontrollens avgrensning synlig og bevarer kontrollen av betydning i sammenheng.

### 6. Validering

[Evalsettet](skills/academic-skill/evals/evals.json) har seks akademiske bestillinger på norsk, én av dem på nynorsk, tre med forventet svar på engelsk og én salgstekst utenfor fagområdet. I første gjennomgang fikk separate agenter de samme ti bestillingene med og uten skillen. De fikk verken fasit eller eksterne kilder. Med skillen valgte agentene å bruke den i ni faglige tilfeller og lot være ved salgsteksten.

| Eval | Observert i første gjennomgang |
| --- | --- |
| 1. Vurderingskriterier | Begge gjorde de tre kriteriene konkrete og ga ett første steg uten å tillegge kildene funn. |
| 2. Språkvask på nynorsk | Begge bevarte forholdstallet, sitatet og årsaksforbeholdet. Begge delte opp det ordrette uttrykket «12 av 18». |
| 3. Kildehenvisning | Begge fant riktig belegg og avviste årsaksslutningen. Med skillen fikk påstandene de tre merkelappene, og svaret oppga side 4 og manglende sammenligningsgrunnlag for økning. |
| 4. Quiz | Begge stilte ett anvendt spørsmål og ventet med fasit. |
| 5. Presentasjon | Begge fordelte fire minutter på tre lysbilder, skilte visning fra tale og holdt funnet til respondentene. |
| 6. Hel oppgave | Begge ga en disposisjon innenfor lærerens regler. Skillen åpnet først skolereferansen selv om nivået var uoppgitt. |
| 7. Excel-utdrag | Begge fant en gjennomsnittsendring på +0,5 poeng for to komplette par. Med skillen oppga svaret også arket, celleområdet og at grunnlaget var et innlimt utdrag. |
| 8. Engelsk språkvask | Begge rettet de oppgitte feilene og beholdt forbeholdene. Svaret uten skillen hadde først en mer idiomatisk innledning. |
| 9. Blandet språk | Begge svarte på engelsk, beholdt nynorsksitatet og brukte APA-henvisningen med de oppgitte feltene. |
| 10. Utenfor fagområdet | Begge leverte to setninger til salgse-posten. Agenten med tilgang til skillen brukte ingen fagreferanser. |

**Omprøve.** Presiserte at språkvask holder talluttrykk samlet, at skolereferansen krever kjent relevant skolekontekst, og at engelske innledninger kan åpne med et konkret verb. En ny agent beholdt «12 av 18» i oppgave 2, brukte bare oppgaveforståelse og skriving i oppgave 6 og åpnet med «This report examines whether …» i oppgave 8. For quiz, presentasjon og den tospråklige sitatoppgaven var det ingen tydelig kvalitetsforskjell i disse svarparene.

**Teknisk kontroll.** Pakketesten sjekker ett arkiv med `academic-skill/` i roten, nødvendige referanser og evaler, og sammenligner innholdet med kildemappen. Hele testsuiten ble kjørt med `python -m unittest discover -s tests`. 20 tester besto, fordelt på 17 skripttester og tre pakketester. Kontrollerte 32 interne og 48 eksterne lenker.

**Avgrensning.** Evalene er stikkprøver fra dette miljøet, med ett svar per oppgave og betingelse i første gjennomgang. Valg av skill ble prøvd ut fra beskrivelsen i selve agentkjøringene. Opplasting, automatisk utløsning og faktisk Office-filleveranse i Claude er ikke bekreftet. Excel-oppgaven brukte et innlimt utdrag.
