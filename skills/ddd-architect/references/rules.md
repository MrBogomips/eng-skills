# DDD rule catalogue

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. A project ADR
may adopt, specialise or waive a rule: then the ADR governs, and a finding cites it instead of reporting the
rule as broken. The tailoring file can switch a rule's variant where the rule says so.

Severity: **high** breaks consistency or correctness at runtime; **medium** lets a later change break it;
**low** costs clarity or maintenance.

## Strategic

| ID | Severity | Rule |
|---|---|---|
| DDD-S1 | medium | Every relationship in the context map names its pattern (partnership, shared kernel, customer/supplier, conformist, anticorruption layer, open host service, published language, separate ways) and which side is upstream. |
| DDD-S2 | medium | Every aggregate lists the invariants it protects, and the other aggregates it references by id. |
| DDD-S3 | medium | Subdomains are classified core, supporting or generic, and a domain vision statement says what makes the core worth the investment. |
| DDD-S4 | medium | A term with two meanings lives in two contexts under two names; no shared model reconciles them. |
| DDD-S5 | low | A bounded context and a deployment unit coincide only when the design says why. |
| DDD-S6 | medium | An external system's model enters a context only through an anticorruption layer or a published language. |

## Tactical

| ID | Severity | Rule |
|---|---|---|
| DDD-T1 | high | A child entity changes only through its aggregate root: no `DbSet`, repository or handler writes it directly. |
| DDD-T2 | high | An aggregate references another aggregate by id only: no navigation property, no containment. |
| DDD-T3 | high | One transaction changes one aggregate. No transaction is shared across aggregates or modules. |
| DDD-T4 | high | An effect on another aggregate travels as a domain event, stored in an outbox in the same transaction as the change that raised it, never as a direct call or a publish after the commit. |
| DDD-T5 | high | An aggregate lives in one module: one module maps its tables and writes it. |
| DDD-T6 | medium | The concurrency token is on the root, and a change to any child bumps it. |
| DDD-T7 | medium | Repositories exist for aggregate roots only. Variant: the tailoring may allow the module's `DbContext` in place of repositories; the rule then applies to the sets the context exposes. |
| DDD-T8 | medium | State is encapsulated: no public setters, collections exposed read-only, changes through behaviour methods that check the invariants and report a business failure in the one way the module has chosen (no mix of outcome styles within a module). |
| DDD-T9 | medium | Invariants are enforced inside the aggregate, not in handlers or services. |
| DDD-T10 | medium | A value object is immutable, compares by value and is mapped as a value (owned type, complex type or converter), not as an entity. |
| DDD-T11 | medium | Aggregate ids are strongly typed (one type per aggregate, with its persistence converter), so ids of different aggregates cannot be swapped. Variant: `ids: primitive` in the tailoring waives it. |
| DDD-T12 | medium | The read side projects straight into DTOs (or reads a read model); it does not hydrate aggregates or go through repositories. |
| DDD-T13 | medium | A rule spanning several aggregates lives in a stateless domain service that changes at most one of them. |
| DDD-T14 | low | A status with behaviour (allowed transitions, per-state rules) is an Enumeration class that owns them. Variant: `status: enum` in the tailoring allows a plain enum when the transitions sit in the aggregate. |
