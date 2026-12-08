# Aggregate root and entity

**Applies to**: Aggregate roots and the entities inside them. Not to value objects, DTOs or read models.

**Contract**
- The root is the only entry point: children are created, changed and removed through the root's methods
  (DDD-T1).
- Every change goes through a behaviour method that checks the invariants before changing state (DDD-T8,
  DDD-T9); state is not settable from outside.
- The root carries the concurrency token, and any change inside the aggregate, children included, makes it
  advance (DDD-T6).
- The root collects the domain events raised by the change, for the transaction to store (DDD-T4).
- Entities are equal by identity; children are reachable only from their root.

**Minimal shape: .NET**

    public sealed class TicketOrder            // or : AggregateRoot<TicketOrderId>
    {
        public TicketOrderId Id { get; }
        public IReadOnlyCollection<OrderLine> Lines { get; }
        public <outcome> Reserve(SeatId seat, Price price);   // see operation-outcome.md
    }

**Local choices**
- A base class (`AggregateRoot<TId>`, `Entity<TId>`) or plain conventions.
- Concurrency token: application-managed version (`IsConcurrencyToken()`, bumped by every behaviour method)
  or database row version (`IsRowVersion()`, `xmin`); a row version only works when the children live in
  the root's row or the root's row is touched on every change.
- Children as owned types (`OwnsMany`) or as entities without a `DbSet` of their own.
- Where events are collected: a list on the root, a returned collection, or a unit of work.
