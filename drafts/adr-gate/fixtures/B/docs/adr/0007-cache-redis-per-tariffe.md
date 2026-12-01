# 0007. Cache Redis per le tariffe

- **Stato:** accettato
- **Data:** 2026-02-15
- **Decisori:** team architettura

## Contesto

Il calcolo di una tariffa interroga tre listini corrieri e richiede fino a 800 ms.

## Decisione

Le tariffe calcolate si salvano in Redis per 15 minuti, chiave per tratta e peso.

## Conseguenze

Risposte sotto i 20 ms per le tratte frequenti. Un servizio Redis in più da gestire.

## Alternative

Nessuna cache: tempi di risposta inaccettabili per il front end.
