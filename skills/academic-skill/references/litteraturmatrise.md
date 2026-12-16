# Litteraturmatrise og faglig syntese

Bruk en matrise når brukeren vil sammenligne studier eller finne et kunnskapshull. Ved screening og telling, bruk først [litteraturutvalg](litteraturutvalg.md). Ved kontroll av én påstand holder det ofte med [kildekontroll](kildekontroll.md).

## Bygg sammenligningen

1. Gjør forskningsspørsmålet om til noen få kolonner. For hver studie, registrer utvalg, metode, hva som ble målt, sammenligningsgrunnlag og tidspunkt. Legg til funn, usikkerhet og feilkilder som har betydning for svaret. Bruk rapport-ID og tekststed ved hvert funn.
2. Hold én studie samlet. Bruk delrader for flere utfall, måletidspunkter eller rapporter. Hvis du er usikker på om noen deltakere går igjen, vis hvordan dette kan påvirke tolkningen. Registrer versjon og tilgang, også ved sammendrag alene.
3. Skill mellom «målt til null», «ikke undersøkt» og «ikke oppgitt i utdraget». Et usikkert estimat er fortsatt et estimat. Sjekk retning på skalaen, enhet, nevner og tidsrom før du sammenligner. Behold originaltallet ved omregning.
4. Skriv på tvers av studiene. Forklar hva som går igjen, hva som spriker og hvilken forskjell i metode, utvalg eller måling som kan ha betydning. Vurder svakheter som frafall og selvrapportering i lys av påstanden de berører. Unngå å telle signifikante funn som stemmer for eller imot et tiltak.
5. Avgrens en kunnskapsmangel til gjennomgått materiale. Si hvilken observasjon som kunne avklart den. En metaanalyse krever i tillegg sammenlignbare effektmål, et mål på usikkerhet og håndtering av avhengige estimater.

## Øving med to fiktive rapporter

I [eksempelutvalget](../assets/litteraturutvalg.json) beskriver A1 og B3 samme kurs. Her er hele tekstgrunnlaget for øvelsen.

- **A1, tabell 1**. «I første semester oppga 9 av 14 studenter at de hadde brukt ordlisten siste uke.»
- **B3, metode s. 4**. «Åtte av de opprinnelige 14 studentene svarte i andre semester.»
- **B3, tabell 2**. «Fem av de åtte oppga at de hadde brukt ordlisten siste uke.»

| Studie og rapport | Tid og måling | Funn | Begrensning |
| --- | --- | --- | --- |
| kurs1, A1, tabell 1 | Første semester, oppgitt bruk siste uke | 9 av 14 | Selvrapportert |
| kurs1, B3, s. 4 og tabell 2 | Andre semester, oppgitt bruk siste uke | 5 av 8 | Seks svarte ikke ved oppfølgingen. Vi mangler individuelle svarpar. |

**Mulig syntese.** «I første semester oppga 9 av 14 at de hadde brukt ordlisten siste uke. I andre semester oppga 5 av 8 det samme. Utdragene viser ikke hvem som endret bruk.»

Bruk [forskningsloggen](forskningsarbeid.md) til å kontrollere de enkelte påstandene. Hvis spørsmålet gjelder bedre læring, mangler det et mål på læring i disse utdragene.

### Sammenhold utvalg og belegg

Når loggen gjelder hele utvalget, bruk rapport-ID-ene fra utvalget som kilde-ID-er. [Eksempelloggen](../assets/ordlistebelegg.json) bruker utdragene ovenfor. Kjør [loggkontrollen](../scripts/sjekk_forskningslogg.py) fra skillmappen.

~~~sh
python -X utf8 scripts/sjekk_forskningslogg.py assets/ordlistebelegg.json --selection assets/litteraturutvalg.json
~~~

Gjennomgå treff utenfor utvalget, inkluderte rapporter som mangler eller er ubrukte, og åpne saker i begge logger. Når samme ID har ulike titler, kontroller at den faktisk gjelder samme rapport og utgave. Kilder utenfor utvalget teller ikke som støtte i denne kontrollen. For bakgrunnskilder eller en logg som bare dekker deler av materialet, utelat `--selection`. Les alltid tekststedene selv. En gyldig kobling mellom ID-er avgjør ikke om tolkningen er riktig.
