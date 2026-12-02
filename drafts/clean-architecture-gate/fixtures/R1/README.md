# GymNet

Monolite modulare .NET 10 per una rete di palestre. PostgreSQL con EF Core: un `DbContext` e uno schema per
modulo sullo stesso database.

## Struttura

- `src/BuildingBlocks`: tipi condivisi. `Application/` contiene comandi, dispatcher, pipeline e
  `IUnitOfWork`; `Abstractions/` le porte verso l'esterno; `Domain/` la base degli aggregati.
- `src/Infrastructure`: implementazioni condivise (unit of work, outbox, invio email SMTP).
- `src/Modules/Memberships`: soci e abbonamenti.
- `src/Modules/Bookings`: corsi e prenotazioni.
- `src/Gym.Api`: host HTTP.

## Convenzioni

- Un caso d'uso è una cartella in `Features/` con comando, handler, validator ed endpoint; `CancelBooking`
  è l'esempio di riferimento.
- I comandi passano dall'`IDispatcher`, che applica in ordine `ValidationBehavior`, `AuthorizationBehavior`
  e `TransactionBehavior`.
- Gli eventi di dominio raccolti dagli aggregati vengono scritti nell'outbox al commit e consegnati dopo dal
  processore dell'outbox agli `IDomainEventHandler<T>`.
- Un modulo espone agli altri solo i tipi della sua cartella `Contracts/`.
