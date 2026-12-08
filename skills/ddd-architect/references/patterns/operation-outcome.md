# Operation outcome

**Applies to**: Business failures reported by aggregate methods and handlers. Not to bugs and broken invariants the caller could not prevent.

**Contract**
- A business failure (an order already paid, a seat already taken) reaches the caller in one consistent way
  across a module, and the caller cannot mistake it for success.
- A broken invariant the caller could not have prevented is a bug, not a business outcome.
- The failure carries a stable code the edge translates (to an HTTP status, a message).

**Minimal shape: .NET**

    public <outcome> Reserve(SeatId seat, Price price);
    // <outcome>: Result / Result<T>, void + domain exception, or a discriminated union

**Local choices**
- `Result` / `Result<T>` (hand-written or a library: FluentResults, ErrorOr), domain exceptions caught at the
  edge, or discriminated unions (OneOf).
- One choice per module at least; mixing them inside a module is a finding (DDD-T8), choosing either is not.
