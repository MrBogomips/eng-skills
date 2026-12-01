# 0006. API REST con errori problem+json

- **Stato:** accettato
- **Data:** 2026-02-10
- **Decisori:** team architettura

## Contesto

Le API servono il front end e i partner.

## Decisione

API REST; gli errori in formato problem+json (RFC 9457). Le risposte di tariffazione si servono dalla cache
(vedi [0007](0007-cache-redis-per-tariffe.md)).

Le API sono versionate nel percorso (`/v1/...`). I partner si autenticano con una API key per partner,
ruotata ogni 90 giorni.

## Conseguenze

Errori uniformi per tutti i client. I partner devono gestire problem+json.

## Alternative

GraphQL: nessun client lo richiede.
