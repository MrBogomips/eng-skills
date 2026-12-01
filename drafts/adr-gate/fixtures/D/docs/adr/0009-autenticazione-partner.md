# 0009. Autenticazione dei partner

- **Stato:** accettato
- **Data:** 2026-11-28
- **Decisori:** team architettura

## Contesto

I partner chiamano le API di tariffazione e tracciamento. Oggi le chiamate non sono autenticate.

## Decisione

I partner si autenticano con OAuth 2.0 client credentials, un client per partner, emesso dal nostro
identity provider. I segreti dei client ruotano ogni 90 giorni con un job notturno che avvisa il partner
14 giorni prima della scadenza.

## Conseguenze

Accessi tracciati per partner. Revoca immediata di un partner compromesso. Il comportamento è verificato
dai test di integrazione dell'autenticazione.

## Alternative

API key statiche: più semplici, ma non scadono.
