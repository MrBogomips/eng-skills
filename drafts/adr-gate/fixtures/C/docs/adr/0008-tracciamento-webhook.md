# 0008. Tracciamento tramite webhook dei corrieri

- **Stato:** accettato
- **Data:** 2026-03-01
- **Decisori:** team architettura

## Contesto

I corrieri offrono webhook o polling.

## Decisione

Il modulo Tracciamento riceve gli aggiornamenti dai webhook dei corrieri; polling solo per chi non li offre.

## Conseguenze

Aggiornamenti quasi in tempo reale. Meno chiamate verso i corrieri.

## Alternative

Solo polling: ritardi fino a 30 minuti.
