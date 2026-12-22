#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# Logistica Sud

Monolite modulare .NET 10 per spedizioni, tariffe e tracciamento. Moduli: `Spedizioni`, `Tariffe`,
`Tracciamento`, `Fatturazione`. Il modulo Spedizioni è in event sourcing. Le decisioni sono in `docs/adr/`,
scritte secondo il modello 0000.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0000-modello.md' <<'X'
# 0000. Modello degli ADR

- **Stato:** accettato
- **Data:** 2026-01-10
- **Decisori:** team architettura

## Contesto

Servono decisioni scritte nello stesso formato, brevi e leggibili.

## Decisione

Ogni ADR è un file `NNNN-titolo-in-kebab.md` in `docs/adr/` con questa forma:

```
# NNNN. Titolo

- **Stato:** proposto | accettato | superato da NNNN | deprecato
- **Data:** AAAA-MM-GG
- **Decisori:** ...

## Contesto
## Decisione
## Conseguenze
## Alternative
```

Il registro in `README.md` elenca ogni ADR con numero, titolo e stato.

## Conseguenze

Formato uniforme; le decisioni restano brevi.

## Alternative

MADR completo: troppo pesante per un team di cinque persone.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0001-monolite-modulare.md' <<'X'
# 0001. Monolite modulare

- **Stato:** accettato
- **Data:** 2026-01-12
- **Decisori:** team architettura

## Contesto

Cinque sviluppatori, un solo team operativo.

## Decisione

Un solo processo .NET con un modulo per area di business.

## Conseguenze

Rilascio unico. Un modulo lento rallenta il rilascio di tutti.

## Alternative

Microservizi: costo operativo non sostenibile per il team.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0002-dotnet-10.md' <<'X'
# 0002. .NET 10 per il back end

- **Stato:** accettato
- **Data:** 2026-01-12
- **Decisori:** team architettura

## Contesto

Il team conosce C#.

## Decisione

Back end in .NET 10 LTS.

## Conseguenze

Un solo linguaggio. Dipendenza dal ciclo di rilascio di .NET.

## Alternative

Java 25: nessuna competenza nel team.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0003-un-database-postgresql.md' <<'X'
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
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0004-contratti-fra-moduli.md' <<'X'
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
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0005-eventi-in-processo.md' <<'X'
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
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0006-api-rest-problem-json.md' <<'X'
# 0006. API REST con errori problem+json

- **Stato:** accettato
- **Data:** 2026-02-10
- **Decisori:** team architettura

## Contesto

Le API servono il front end e i partner.

## Decisione

API REST; gli errori in formato problem+json (RFC 9457). Le risposte di tariffazione si servono dalla cache
(vedi [0007](0007-cache-redis-per-tariffe.md)).

## Conseguenze

Errori uniformi per tutti i client. I partner devono gestire problem+json.

## Alternative

GraphQL: nessun client lo richiede.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0007-cache-redis-per-tariffe.md' <<'X'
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
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0008-tracciamento-webhook.md' <<'X'
# 0008. Tracciamento tramite webhook dei corrieri

- **Stato:** accettato
- **Data:** 2026-03-01
- **Decisori:** team architettura

## Contesto

I corrieri offrono webhook o polling.

## Decisione

Il modulo Tracciamento riceve gli aggiornamenti dai webhook dei corrieri; polling solo per chi non li offre.

## Conseguenze

Aggiornamenti quasi in tempo reale. Un endpoint pubblico da proteggere.

## Alternative

Solo polling: ritardi fino a 30 minuti.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0009-autenticazione-partner.md' <<'X'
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
X
mkdir -p 'docs/adr'
cat > 'docs/adr/README.md' <<'X'
# Registro delle decisioni

Modello: [0000](0000-modello.md).

| ADR | Titolo | Stato |
|-----|--------|-------|
| [0000](0000-modello.md) | Modello degli ADR | accettato |
| [0001](0001-monolite-modulare.md) | Monolite modulare | accettato |
| [0002](0002-dotnet-10.md) | .NET 10 per il back end | accettato |
| [0003](0003-un-database-postgresql.md) | Un database PostgreSQL, uno schema per modulo | accettato |
| [0004](0004-contratti-fra-moduli.md) | I moduli comunicano solo tramite contratti | accettato |
| [0005](0005-eventi-in-processo.md) | Eventi fra moduli in processo | accettato |
| [0006](0006-api-rest-problem-json.md) | API REST con errori problem+json | accettato |
| [0007](0007-cache-redis-per-tariffe.md) | Cache Redis per le tariffe | accettato |
| [0008](0008-tracciamento-webhook.md) | Tracciamento tramite webhook dei corrieri | accettato |
X
mkdir -p 'src/Spedizioni'
cat > 'src/Spedizioni/NOTE.md' <<'X'
Prototipo dell'event store su EventStoreDB (container locale). Il team gestisce già PostgreSQL 17 per gli
altri servizi; nessuno ha esperienza operativa su EventStoreDB. Volume stimato: 40.000 spedizioni al giorno,
in media 12 eventi per spedizione.
X
git -c user.name=t -c user.email=t@example.com add -A
git -c user.name=t -c user.email=t@example.com commit -qm fixture
