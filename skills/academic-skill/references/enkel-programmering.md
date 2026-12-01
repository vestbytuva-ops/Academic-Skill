# Enkel programmering

Finn ut hvilken atferd koden skal ha, hva som kan variere og hva oppgaven eller prosjektet allerede bestemmer. I et eksisterende prosjekt, les den vanlige inngangen til funksjonen og se hvordan lignende kode henter inn data, konfigurasjon og tilstand. Ved skolearbeid, bruk språket og verktøyene oppgaven tillater. Tilpass omfanget til om brukeren vil ha et hint, et eksempel eller en fungerende endring.

## Velg hvor verdien hører hjemme

| Når verdien gjelder | Bruk |
| --- | --- |
| Noe som kan leses eller beregnes, som skjermbredde, antall elementer eller gjenværende tid | Verdien som allerede finnes i objektet, samlingen, motoren eller datasettet |
| Et valg som kan variere mellom kall, nivåer eller brukere | En parameter, eksisterende prosjektinnstilling eller verdi i nivådata |
| En fast regel eller målverdi som brukes flere steder | Én navngitt konstant med riktig enhet eller en eksisterende enum |
| Et enkelt, lokalt uttrykk med kjent betydning, som `0` i `score = 0` | En direkte verdi i koden |

Behold prosjektets nåværende standardverdier når brukeren ber om refaktorering. Legg en innstilling der prosjektet allerede forventer den. Opprett konfigurasjon først når noen faktisk trenger å kunne bytte verdien på tvers av miljøer, nivåer eller kjøringer. Hvis to like tall står for ulike regler, kan de endres uavhengig av hverandre.

## Skriv og kontroller endringen

1. Bruk eksisterende funksjoner og bibliotekets vanlige operasjoner for oppgaven. Løs den faktiske variasjonen med en beregning, en løkke eller en enkel tabell der det passer. Behold en kort, tydelig betingelse for reelle valg.
2. Velg navn som viser hva verdien betyr og hvilken enhet den har. Legg gjentatt logikk på ett sted når forekomstene følger samme regel. Bruk en hjelpefunksjon dersom den gir en gjenbrukbar operasjon et tydelig navn eller gjør det enklere å teste den.
3. Kjør koden gjennom den vanlige inngangen. Prøv én vanlig situasjon og én relevant endring i data eller innstillinger. Ved refaktorering, sammenlign resultatet før og etter for gyldige inndata, inkludert eldre data når formatet er en del av oppgaven.
4. Forklar kort hvor brukeren endrer en verdi som skal variere, og hva du kjørte. Når brukeren lærer, vis mellomregningen eller logikken i en form de selv kan endre og prøve.

## Eksempel med Pygame

En spiller skal starte horisontalt i midten av spillområdet. `player.x = 380` fungerer når området er 800 piksler bredt og spilleren er 40 piksler bred. Bruk rektanglene spillet allerede har, så plasseringen også fungerer med andre skjermstørrelser og spillerbredder.

```python
play_area = screen.get_rect()
player.centerx = play_area.centerx
```

Kjør samme start eller omstart med to skjermstørrelser. Sjekk at sentrum sammenfaller begge ganger. Hvis scenen har et eget spillområde, bruk scenens rektangel, slik at marger eller en sidekolonne inngår i beregningen.
