# Repository

**Applies to**: Write-side persistence access to aggregate roots (`persistence: repository`; with `dbcontext`, the sets the context exposes). Not to the read side.

**Contract**
- Persistence access for writes exists per aggregate root only, and loads and saves the whole aggregate
  (DDD-T7).
- No query surface for lists or reports: the read side serves those (DDD-T12).

**Minimal shape: .NET**

    public interface ITicketOrders
    {
        Task<TicketOrder?> Get(TicketOrderId id, CancellationToken ct);
        void Add(TicketOrder order);
    }

**Local choices**
- A repository per root, or the module's `DbContext` used directly (`persistence: dbcontext` in the
  tailoring), with sets exposed for roots only.
- Who saves: the repository, a unit of work, or the handler through the context.
