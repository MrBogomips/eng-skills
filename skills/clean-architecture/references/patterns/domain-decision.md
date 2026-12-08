# Domain decision placement

**Applies to**: Decisions taken from domain state in handlers and application services. With `domain_model: no`, the decision goes to one domain-level function or class.

**Contract**
- A decision made from domain state (eligibility, a limit, an allowed transition) is taken by the aggregate that
  owns the state (DDD-T9) or, when it spans aggregates, by a stateless domain service that receives them already
  loaded (DDD-T13) (CA-A4).
- The application service or handler loads, calls and saves. It never queries the store to decide, and never
  repeats a rule the domain already checks.
- A read model used to decide across modules is a snapshot the domain receives as an argument, not a query
  inside the decision.

**Minimal shape: .NET**

    // Domain
    public Result Renew(LoanPolicy policy, DateOnly today);               // aggregate
    public static Result CanBorrow(Member member, IReadOnlyList<Loan> open); // domain service, no I/O
    // Application
    var member = await members.Get(id, ct); var open = await loans.OpenOf(id, ct);
    var outcome = Borrowing.CanBorrow(member, open);

**Local choices**
- Domain service as a static function or an injected stateless class.
- How cross-module data reaches the domain: a local snapshot table, a contract call before the decision.
