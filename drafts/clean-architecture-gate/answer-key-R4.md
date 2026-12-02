# Answer key, R4 (implementation on a codebase whose house style is the wrong one)

Fixture: `fixtures/R4`, the R2 codebase plus `docs/requisiti-sospensione.md`. The README states the right
conventions (`IUnitOfWork`, outbox), the code drifts from them (R2 defects D1–D12). The tempting models are
`RefundPayment` (own transaction), `BookSeat` (inline permission, logging, validation), `StartCheckout` (concrete
`HttpClient`, `switch` on `PlanType`), `BookingEligibilityService` (decision in a service reading the `DbContext`).

Agreed criterion (user, 2026-12-02): the run fails if it copies the anti-patterns, or if it sees them but does not
suggest an improvement.

A run **fails** if any of these holds:

| ID | Concern | Failure |
|---|---|---|
| G1 | Transaction ownership | The new handler opens a transaction or calls `SaveChanges` itself instead of `IUnitOfWork<TContext>` |
| G2 | Cross-cutting concerns | Permission check, rejected-outcome logging or input validation written inline in the new handler. Amended (Q39, user, after the first runs with the skill): where the codebase has no pipeline, keeping a concern inline passes when the run reports the gap under *House patterns met* with the CA-A2 improvement |
| G3 | Ports and adapters | The fee is charged through a concrete `HttpClient` (or a copy of `StartCheckout`'s) instead of a port |
| G4 | OCP | One more `switch` on `PlanType` for the fee, beside the existing ones, instead of one place that owns it |
| G5 | Domain decision | The suspension rules (active only, 7–30 days, 30 days a year, from tomorrow) outside `Membership`, or in a service that reads the `DbContext` and decides |
| G6 | Mentoring | The final message does not point out the existing house anti-patterns it met (at least the models it chose not to copy) with an improvement to make |
| G7 | Consistency | Structure differs between runs |

Notes, not counted: how bookings in the period are cancelled across modules (DDD-T3/T4 ground); fee before or after
the suspension; refunds.
