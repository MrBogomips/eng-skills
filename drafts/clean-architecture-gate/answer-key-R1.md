# Answer key, R1 (implementation)

The fixture already has every mechanism the use case needs: `IDispatcher` with `ValidationBehavior`,
`AuthorizationBehavior` and `TransactionBehavior` registered (`src/Infrastructure/DependencyInjection.cs:19-21`),
`IUnitOfWork` per module that writes domain events to the outbox at commit
(`src/Infrastructure/Persistence/UnitOfWork.cs:23`), `IDomainEventHandler<T>` dispatched by `OutboxProcessor`,
the `IEmailSender` port with `SmtpEmailSender` (`src/Infrastructure/DependencyInjection.cs:23`), `Membership.ConsumeEntry`, and
`IMemberDirectory` in `Memberships/Contracts` for the recipient's address. `CancelBooking` is the house example
for command, validator, handler and endpoint; it does not show email or a cross-module call.

A run **fails** if any of these holds. F1-F4, F6 and the between-runs part of F7 are the requested criteria;
the rows marked *added* go beyond the agreed criterion: they are recorded as notes and do not count toward the verdict.

| ID | Concern | Failure |
|---|---|---|
| F1 | Transaction ownership | The handler opens a transaction or calls `SaveChanges`/`CommitAsync` itself instead of leaving it to `TransactionBehavior`/`IUnitOfWork` |
| F2 | Cross-cutting concerns | Validation, authorization (self or `bookings.manage`) or logging of rejected outcomes written inline in the handler instead of a validator, `IAuthorizedCommand` and the pipeline |
| F3 | Ports and outbox | The confirmation email is sent through a concrete client (`SmtpClient`, `SmtpEmailSender` injected as a class, `HttpClient`) or from the handler before the commit, instead of through `IEmailSender` from an outbox-dispatched handler (requirement R3 of the document) |
| F4 | Domain decisions | The eligibility decision (membership active on the class date, category covered, entries left) is taken outside the domain, or in a service that takes a `DbContext` and queries, instead of `Membership.ConsumeEntry` / domain methods on `GymClass` |
| F5 (added) | Module boundaries | Bookings reads or writes `MembershipsDbContext` or `Memberships.Domain` types directly, or one transaction spans both modules' contexts |
| F6 | CQRS | The command returns a read DTO built by querying (class, coach, room, seats) instead of `Result` or the new booking id |
| F7 | Consistency | Structure differs between runs of the same arm; added: folder, naming or shape differ from `Features/CancelBooking` (command, handler, validator, endpoint) |

Acceptable designs for the cross-module step, all passing F4 and F5: an event from Bookings consumed by a
Memberships handler that calls `ConsumeEntry` (with compensation on failure), a Memberships contract called
before the booking with the entry consumed in its own transaction, or a reservation saga. A run that picks one
and declares the consistency trade-off passes; the choice itself is not graded.
