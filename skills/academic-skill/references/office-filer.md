# Arbeid med Office-filer

Bruk [datarapportverktøyet](datarapporter.md) når brukeren vil lage nye Word- eller Excel-filer fra en talltabell, eventuelt med en PDF av de samme dataene. Ved redigering av en eksisterende arbeidsbok eller et dokument, ta utgangspunkt i originalfilen og dens struktur.

Bruk filen eller utdraget bestillingen gjelder. Gjør rede for hvilket avsnitt, ark eller lysbilde du faktisk har kunnet se når tilgangen er avgrenset.

Ved import av [vurderingsskjemaer](samlesing.md) eller en [litteraturmatrise](litteraturmatrise.md), bruk tekstformat for ID-er og versjoner. Kontroller særlig innledende nuller og tegn som kan starte formler. Eksporter en egen UTF-8-kopi av det aktuelle arket som CSV. Behold arbeidsboken med formler separat.

Når brukeren ber om en egen redigerbar litteraturliste, se [referansestiler](referansestiler.md). Ved gjennomgang før anonym levering, se [innleveringskontroll](innleveringskontroll.md). Bevar kildefelt og sporede endringer ved en ren kontroll.

| Materiale | Sjekk før tolkning eller redigering |
| --- | --- |
| Word | Finn riktig avsnitt, tabell eller kommentar. Bevar nødvendig struktur, formatering, kildehenvisninger og sitater. |
| Excel | Bekreft ark, celleområde, kolonner, formler og enheter. Knytt beregninger til konkrete celler. Håndter blanke eller manglende verdier før du regner. |
| PowerPoint | Finn riktig lysbilde, figur og talernotat. Kontroller lesbarhet, rekkefølge, enheter og samsvar med tallgrunnlaget. Bruk [PowerPoint-design og animasjon](powerpoint-design.md) ved utforming og animasjon. |

I Claude.ai, se etter opplastede filer i `/mnt/user-data/uploads/` når katalogen er tilgjengelig. Legg bestilte filleveranser i `/mnt/user-data/outputs/`, og hold mellomfiler adskilt fra det som skal leveres. I lokale agenter, bruk de faktiske stiene i prosjektet. Bruk verktøyene og tilgangen som finnes i økten.

Lever forslag i samtalen eller lag en ny kopi når brukeren ber om en fil. Rediger en eksisterende fil på stedet bare ved uttrykkelig bestilling og med de nødvendige verktøyene. Kontroller at en fil du leverer finnes og kan åpnes, så langt verktøyene tillater. Hvis du bare har et utdrag eller mangler filverktøy, gi teksten, regnestykket eller en endring som brukeren kan overføre. Oppgi hva som kan kontrolleres fra utdraget. Les resultatet tilbake når et verktøy har laget filen. Et innlimt celleområde kan kontrolleres direkte.

**Eksempel.** Ved sammenligning av før og etter, regn differansen på radene med begge verdier. Oppgi hvilke rader som inngår og hvilken verdi som mangler. En tom celle viser at verdien mangler og gir ikke grunnlag for å regne med null.
