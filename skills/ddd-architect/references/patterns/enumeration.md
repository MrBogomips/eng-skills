# Enumeration

**Applies to**: Statuses or kinds with transitions or per-state rules (`status: enumeration`). Not to plain labels, or with `status: enum`.

**Contract**
- A status or kind with behaviour owns that behaviour: allowed transitions and per-state rules live in one
  place, not in `switch` blocks spread across handlers (DDD-T14).
- The set of values is closed and named; persisted by a stable name or code.

**Minimal shape: .NET**

    public sealed class TicketOrderStatus      // or : Enumeration
    {
        public static readonly TicketOrderStatus Reserved, Paid, Cancelled;
        public bool CanMoveTo(TicketOrderStatus next);
    }

**Local choices**
- An Enumeration class, a plain `enum` with the transitions in the aggregate (`status: enum` in the
  tailoring), or a state pattern when states carry data.
- Persisted by name or by numeric code.
- A library (SmartEnum, Ardalis) or hand-written.
