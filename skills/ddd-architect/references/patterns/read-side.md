# Read side (CQRS)

**Applies to**: Queries and read endpoints. Not to command handlers.

**Contract**
- Queries return DTOs shaped for their screen or API, built by projection: filtering, sorting and
  aggregation happen in the store, not in memory (DDD-T12).
- Queries never load aggregates, never go through repositories, never change state.

**Minimal shape: .NET**

    db.TicketOrders.AsNoTracking()
      .Where(o => o.EventId == eventId)
      .Select(o => new OrderSummary(o.Id, o.Lines.Count, o.Total.Amount))

**Local choices**
- Projection on the write store (`read_side: projection`) or a separate read model fed by events
  (`read_side: read-model`).
- EF Core projections, raw SQL or Dapper for the read side.
