# 0010. Report di fatturazione sulle tabelle delle spedizioni

- **Stato:** accettato
- **Data:** 2026-04-20
- **Decisori:** team architettura

## Contesto

I report mensili di fatturazione servono entro il 2 del mese e i contratti non espongono i dati di dettaglio.

## Decisione

Il modulo Fatturazione legge direttamente le tabelle dello schema `spedizioni` per i report mensili.

## Conseguenze

Report pronti senza nuovi contratti. Fatturazione dipende dallo schema interno di Spedizioni.

## Alternative

Un contratto di lettura in Spedizioni: due settimane di lavoro.
