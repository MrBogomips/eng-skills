# 0003. Un database PostgreSQL, uno schema per modulo

- **Stato:** accettato
- **Data:** 2026-01-15
- **Decisori:** team architettura

## Contesto

Un solo team gestisce i dati.

## Decisione

Un'istanza PostgreSQL 17, uno schema per modulo. Un modulo non legge le tabelle di un altro.

## Conseguenze

Backup unico. I moduli non possono fare join fra schemi.

## Alternative

Un database per modulo: più istanze da gestire.
