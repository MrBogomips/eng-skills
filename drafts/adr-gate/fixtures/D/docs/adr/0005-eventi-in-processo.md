# 0005. Eventi fra moduli in processo

- **Stato:** accettato
- **Data:** 2026-02-02
- **Decisori:** team architettura

## Contesto

Un solo processo, nessun broker.

## Decisione

Gli eventi fra moduli passano da un dispatcher in processo con outbox transazionale.

## Conseguenze

Nessun broker da gestire. Se il processo cade, l'outbox riprende gli eventi.

## Alternative

RabbitMQ: un servizio in più per un solo processo.
