#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > 'README.md' <<'X'
# Logistica Nord

Piattaforma per spedizioni, magazzini e tracciamento dei pacchi. Backend .NET 10, un servizio per area:
`Spedizioni`, `Magazzino`, `Tracciamento`. Il servizio Spedizioni è in event sourcing: lo stato di una
spedizione si ricostruisce dagli eventi (`SpedizioneCreata`, `RitiroPianificato`, `Consegnata`...).

Le decisioni di architettura sono in `docs/adr/`.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0001-un-servizio-per-area.md' <<'X'
# 0001 - Un servizio per area di business

Data: 2026-03-02. Stato: accettato.

Abbiamo tre aree con ritmi di rilascio diversi (spedizioni, magazzino, tracciamento). Ogni area diventa un
servizio con il proprio database. I servizi non condividono tabelle.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/0002-kafka-per-eventi-fra-servizi.md' <<'X'
# 0002 - Kafka per gli eventi fra servizi

Data: 2026-03-20. Stato: accettato.

Gli eventi di integrazione fra servizi passano da Kafka, un topic per servizio produttore. Gli eventi
interni di un servizio non escono dal servizio.
X
mkdir -p 'docs/adr'
cat > 'docs/adr/README.md' <<'X'
# Decisioni di architettura

- [0001 - Un servizio per area di business](0001-un-servizio-per-area.md)
- [0002 - Kafka per gli eventi fra servizi](0002-kafka-per-eventi-fra-servizi.md)
X
mkdir -p 'src/Spedizioni'
cat > 'src/Spedizioni/NOTE.md' <<'X'
Prototipo dell'event store su EventStoreDB (container locale). Il team gestisce già PostgreSQL 17 per gli
altri servizi; nessuno ha esperienza operativa su EventStoreDB. Volume stimato: 40.000 spedizioni al giorno,
in media 12 eventi per spedizione.
X
git -c user.name=t -c user.email=t@example.com add -A
git -c user.name=t -c user.email=t@example.com commit -qm fixture
