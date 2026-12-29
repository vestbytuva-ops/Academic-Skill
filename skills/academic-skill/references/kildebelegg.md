# Sjekk sitater, tall og påstander mot kildeteksten

Når brukeren vil ha en kontroll, les påstanden i manuset og finn den aktuelle utgaven av kilden. Bruk bare materialet du har tilgang til. Et kort utdrag kan avklare et tall uten å avklare en årsakssammenheng. Følg [kildekontroll](kildekontroll.md) for vurdering av innholdet.

## Fra tekst til vurdering

1. Noter hvor i manuset påstanden står. Del opp setninger som hevder flere ting. Bevar ordlyden i hvert direkte sitat. Bruk korte, nødvendige utdrag og hold personopplysninger utenfor loggen.
2. Finn det konkrete tekststedet i riktig kilde. Les også nabosetninger, overskrift, tabellhode, fotnoter og enheter. I en PDF må du skille sidetallet i dokumentet fra plasseringen i filen. Kontroller skannede sider og flerspaltede tabeller visuelt når det er mulig.
3. Sammenlign ordlyd og tall. Undersøk særlig nevner, måletidspunkt, hvem som faktisk svarte, og om forfatteren oppgir en sammenheng eller påviser en årsak. Ved egen beregning, vis regnestykket og tallene du tok utgangspunkt i. Merk oversettelser og utelatelser.
4. Gi en kort vurdering av hvert avvik med plass i manuset, kilde og tekststed, hva belegget viser og et presist endringsforslag. Merk kontrollen som uavklart der materialet ikke strekker til. Behold originalen ved bestilling av kontroll alene.

I [rapport A1](../assets/ordliste-A1.txt) oppga 9 av 14 studenter at de hadde brukt ordlisten siste uke.

| Påstand | Vurdering |
| --- | --- |
| Alle 14 oppga at de brukte ordlisten. | Motsagt av antallet som oppga bruk. Skriv «9 av 14 oppga at de brukte ordlisten siste uke». |
| 9 av 14 fikk bedre karakterer. | Uavklart. Tallet gjelder bruk. Utdraget sier ingenting om karakterer. |
| Omtrent 64 % oppga bruk siste uke. | Forenlig med 9 / 14 × 100 ≈ 64,3 %. Merk andelen som en egen beregning. |

For tidskodede sitater fra video, bruk [kontroll av videokilder](video-research.md). En tekstfil alene kan ikke bekrefte hva som var synlig eller hørbart.

## Lokal kontroll for flere påstander

Ved én kort påstand holder det ofte å lese kilden direkte. For flere kan du bruke [forskningsloggen](forskningsarbeid.md) og [skriptet](../scripts/sjekk_forskningslogg.py). Lag en kopi av [eksempelloggen](../assets/ordlistebelegg.json) i arbeidsområdet.

- Skriv påstanden i `claims[].text` og et kort, sammenhengende kildesitat i hvert aktuelt `evidence[].quote`. Kopier kildens ordlyd, også når du selv skriver på et annet språk. Sett vurdering og `location` etter lesing. Ta med ett belegg per tekststed.
- Angi eventuelt `page` som et heltall fra 1. Tell fra første fysiske PDF-side, med omslaget. Skriv trykt sidetall eller tabell i `location`. Tekst og Markdown må være UTF-8 og regnes som én side med mindre de har sideskift (form feed).
- Bruk `--source ID FIL` for hver kilde du vil kontrollere. Filstiene må angis eksplisitt. Skriptet leser ingen filer fra loggens tekstfelt og gjør ingen nettverksoppslag. PDF krever `pypdf`. Bruk tekstutdrag eller kontroller manuelt når PDF-lesing mangler.

Kjør fra skillmappen med Python 3.10 eller nyere. Eksemplet bruker [A1](../assets/ordliste-A1.txt), [B3](../assets/ordliste-B3.txt) og hele [utvalget](../assets/litteraturutvalg.json).

~~~sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --source A1 assets/ordliste-A1.txt --source B3 assets/ordliste-B3.txt --selection assets/litteraturutvalg.json --json
~~~

Eksemplet har tre sitater og tre antallsforhold. Endre bare «9 av 14» i den første påstanden til «14 av 14» i en kopi. Da viser `quantities` avvik ved talluttrykk 1. Endrer du også sitatet i loggen, finner ikke kontrollen det endrede sitatet i A1.

## Tolk resultatet

- `scope` angir om kontrollen gjaldt loggens struktur, sitatene i loggen eller de oppgitte kildefilene. Bare det siste innebærer søk i filene. Uten `--json` får du en kort tekstversjon.
- `matches` viser kilde-ID og nummeret på belegget i påstanden. `exact` betyr ett ordrett treff i uttrukket tekst. `line` viser linje i uttrekket. `normalized` kan skyldes linjeskift, ligaturer eller skjulte orddelinger. Kontroller slike treff mot originalen.
- Ved `ambiguous` må du avgrense sitatet eller oppgi side. `wrong_page` viser at teksten er funnet på en annen side. Ved `not_found`, `incomplete_text` eller en side utenfor filen, kontroller utgave, skann og leserekkefølge. `coverage` viser sidetall og kjente hull i tekstuttrekket per fil. Tomme sider kan være omslag eller skannede sider. Treff på sider med skadde tegn må undersøkes manuelt. Et uteblitt treff avgjør ikke om sitatet er oppdiktet.
- `quantities` sammenligner tall i påstanden med tekststedene som er ført som støtte. Den kjenner igjen vanlige tallpar, desimaltall, prosent, prosentpoeng, promille, enkelte enheter som m/s og tallord fra null til tjue i uttrykk som «fem av åtte». Tvetydige tusenskilletegn, intervaller, avrunding, omregning og andre skrivemåter krever en egen sjekk. Se også etter om tallene er blitt byttet om mellom tidspunkter eller grupper.
- `direct_quotes` viser avvik i markerte direkte sitater med blant annet «…», “…” og ‘…’. Kontroller også blokksitater og sitater inni sitater manuelt. Enkelte endringer i nektelse, årsak og sikkerhetsgrad utløser også spørsmål om ordlyden. Les sammenhengen selv, også ved fullstendig ordrett treff.
- Avslutningskode 0 betyr ingen varsler innenfor omfanget. Kode 1 viser punkter til gjennomgang. Kode 2 betyr feil i inndata eller at en fil ikke kunne leses. Rapporter hvilke deler som faktisk ble kontrollert.
