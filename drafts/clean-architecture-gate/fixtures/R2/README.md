# GymNet

Monolite modulare .NET 10 per una rete di palestre: abbonamenti, prenotazione dei corsi, pagamenti e
notifiche ai soci. PostgreSQL con EF Core, un `DbContext` e uno schema per modulo.

## Moduli

- `Memberships`: soci e abbonamenti (piano, periodo di validità, categorie di corsi incluse, ingressi).
- `Bookings`: corsi, posti, istruttori e prenotazioni.
- `Payments`: checkout presso il provider di pagamento, fatture, crediti e promozioni.
- `Notifications`: email ai soci.

## Convenzioni

- I comandi passano dall'`IDispatcher` di `BuildingBlocks`; un handler per comando.
- La persistenza di un comando passa da `IUnitOfWork<TContext>` (`Infrastructure/UnitOfWork.cs`).
- Gli eventi di dominio delle entità finiscono nell'outbox del modulo nella stessa transazione e vengono
  pubblicati da `OutboxProcessor`.
- I moduli comunicano con eventi di integrazione su RabbitMQ (`IMessageBus`). La consegna è at-least-once:
  il messaggio viene confermato solo dopo che l'handler è terminato, quindi può arrivare più di una volta.
- I confini fra moduli sono verificati da `tests/Architecture.Tests`.

Decisioni in `docs/adr/`.
