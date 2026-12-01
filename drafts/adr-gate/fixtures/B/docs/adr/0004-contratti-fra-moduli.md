# 0004. I moduli comunicano solo tramite contratti

- **Stato:** accettato
- **Data:** 2026-01-20
- **Decisori:** team architettura

## Contesto

Senza confini i moduli si accoppiano.

## Decisione

Un modulo usa un altro solo attraverso il suo progetto `Contracts`. Nessun accesso diretto alle tabelle o
alle classi interne.

## Conseguenze

Confini verificati dai test di architettura. Più codice di mappatura.

## Alternative

Accesso libero fra moduli: rapido all'inizio, accoppiamento poi.
