# Domain event and outbox

**Applies to**: Effects of one aggregate on another, inside or across modules. Not to changes within one aggregate.

**Contract**
- An effect on another aggregate travels as a domain event, named in the past tense, raised by the aggregate
  that changed (DDD-T4).
- The event is stored in the same transaction as the change that raised it (outbox), and delivered after the
  commit, at least once.
- Handlers are idempotent and change one aggregate each, in their own transaction (DDD-T3).
- Events that leave the module are integration events in a public contract, not the domain types themselves.

**Minimal shape: .NET**

    public sealed record SeatReserved(TicketOrderId OrderId, SeatId Seat, DateTimeOffset OccurredAt);
    // outbox row written in the same SaveChanges; a dispatcher publishes and marks it processed

**Local choices**
- How events reach the outbox: a `SaveChangesInterceptor`, the unit of work, or the handler.
- Dispatcher: a hosted service, the broker library's outbox (MassTransit, Wolverine, NServiceBus) or CDC.
- In-process mediator or broker for delivery; inbox table or natural idempotency on the consuming side.
