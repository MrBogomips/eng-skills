# Logistica Nord

Piattaforma per spedizioni, magazzini e tracciamento dei pacchi. Backend .NET 10, un servizio per area:
`Spedizioni`, `Magazzino`, `Tracciamento`. Il servizio Spedizioni è in event sourcing: lo stato di una
spedizione si ricostruisce dagli eventi (`SpedizioneCreata`, `RitiroPianificato`, `Consegnata`...).

Le decisioni di architettura sono in `docs/adr/`.
