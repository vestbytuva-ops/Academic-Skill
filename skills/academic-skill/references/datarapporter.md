# Datarapporter i Word, Excel og PDF

Velg format etter hva leseren skal gjøre. I Word kan leseren redigere teksten og åpne diagrammets innebygde data. I Excel kan leseren endre observasjonene og se formler og diagram beregnes fra cellene. En PDF passer når rapporten skal leses, skrives ut eller deles med fast sideoppsett. Lag de formatene brukeren bestiller.

## Klargjør tallgrunnlaget

Når grunnlaget er rådata, bruk [kvantitativ analyse](kvantitativ-analyse.md) før du legger tallene inn i rapporten.

Ta utgangspunkt i tabellen eller celleområdet brukeren har oppgitt. Hver rad har én kategori og én til fire tallserier med samme enhet. Behold rekkefølgen og fortegnene. En tom måling kan være ukjent. Avklar eller oppgi hvordan den håndteres før eksport. Brukerens oppgitte tabell eller en presis ark- og cellereferanse kan stå som kilde. Bruk oppgitt språk og skriv et sammendrag bare når dataene gir dekning for det.

Kopier strukturen fra [eksempeldataene](../assets/rapport-eksempel.json). Bruk `title` for rapporttittel, `category` for kategoriaksen, `unit` for felles enhet, `series` for kolonnenavn og `rows` for observasjonene. Hver rad begynner med en tekstetikett, etterfulgt av ett JSON-tall per serie. Oppgi `source`. `summary` er valgfritt. `language` kan være `nb` eller `en`, med bokmål som standard. Bruk korte kolonnenavn som kan leses på et ark. Skill målinger med forskjellige enheter i separate rapporter.

## Lag filene

Bruk høyst 15 signifikante sifre for tall som skal deles med Excel. PDF-verktøyet bruker en innebygd font for blant annet norsk og engelsk. Når kategoriene eller serienavnene blir for mange eller lange til et leselig PDF-diagram, viser rapporten hele datatabellen. Word og Excel beholder de redigerbare diagrammene.

Kjør [rapportgeneratoren](../scripts/lag_rapport.py) med Python 3.10 eller nyere fra skillmappen. Velg en fil med ønsket endelse, eller en ny mappe uten filendelse for alle tre formatene.

```sh
python scripts/lag_rapport.py data.json resultat/lesesal.docx
python scripts/lag_rapport.py data.json resultat/alle-formater
```

Et enkelt filnavn kan også slutte på `.xlsx` eller `.pdf`. En ny rapportmappe får `rapport.docx`, `rapport.xlsx` og `rapport.pdf`. Hold brukernes data og utdata utenfor skillmappen. Bruk et nytt filnavn som standard, eller legg til `--overwrite` når brukeren uttrykkelig vil erstatte én eksisterende rapportfil. Velg alltid en ny mappe for de tre formatene samlet.

Excel bruker XlsxWriter, Word bruker python-docx og XlsxWriter, og PDF bruker ReportLab. Installer bare bibliotekene formatet trenger i Python-miljøet som kjører kommandoen. For alle formatene samlet kan du bruke `python -m pip install python-docx XlsxWriter reportlab`.

## Kontroller resultatet

Les tilbake kategoriene og minst én verdi fra hver serie. Sammenlign kilde, enhet og et ytterpunkt med grunnlaget. I Word kan du velge diagrammet og åpne **Rediger data** for å se den innebygde tabellen. I en kopi av Excel-filen kan du endre én observasjon og kontrollere at oppsummeringen og diagrammet følger endringen. Sjekk PDF-en i faktisk størrelse, særlig overskriftsraden etter et sideskift og tekster ved diagrammet. Se [PDF og utskrift](pdf-og-utskrift.md) for sidekontroll.

Når brukeren vil revidere en eksisterende fil med kommentarer, sporede endringer, pivottabeller eller et bestemt oppsett, bruk [Office-veiledningen](office-filer.md) og et verktøy som bevarer disse objektene. Rapportgeneratoren lager nye filer fra tallgrunnlaget.
