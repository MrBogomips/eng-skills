# 0009. Cache in processo per le tariffe

- **Stato:** proposto
- **Data:** 2026-04-08
- **Decisori:** team architettura

## Contesto

Con un solo processo, Redis aggiunge un servizio da gestire per una cache che sta in memoria.

## Decisione

Le tariffe calcolate si salvano nella cache in memoria del processo (`HybridCache`) per 15 minuti.

## Conseguenze

Un servizio in meno. La cache si svuota a ogni rilascio.

## Alternative

Redis: un servizio in più per un solo processo.
