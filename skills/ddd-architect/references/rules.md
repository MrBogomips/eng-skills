# DDD rule catalogue

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. An accepted ADR whose
`realizes` lists a rule adopts, specialises or waives it: then the ADR governs, and a review reports the case
under *Waived by the project* instead of as a finding. A proposed ADR waives nothing. The tailoring file chooses
a rule's variant where the *Variants* field names one; a variant is not a waiver.

Severity: **high** breaks consistency or correctness at runtime; **medium** lets a later change break it;
**low** costs clarity or maintenance.

Fields: *Applies to* says where the rule applies and where it does not; *Variants* names the tailoring key and
the values that switch it (`—`: none); *Verified by* says how it is checked: `review` is the reviewer's reading,
with the criterion when the rule text does not already give it; `architecture tests` when the project has them
(pattern `architecture-tests`). Architecture tests are code, not the model's reading (EFF-4): they run with the
unit tests, selected by the same change scope (EFF-1), and in full on the integration branch.

## Strategic

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| DDD-S1 | medium | Every relationship in the context map names its pattern (partnership, shared kernel, customer/supplier, conformist, anticorruption layer, open host service, published language, separate ways) and which side is upstream. | Context maps and strategic design documents. | — | review: every edge has a pattern and an upstream side. |
| DDD-S2 | medium | Every aggregate lists the invariants it protects, and the other aggregates it references by id. | Aggregates in design documents. Not to code without a design document. | — | review |
| DDD-S3 | medium | Subdomains are classified core, supporting or generic, and a domain vision statement says what makes the core worth the investment. | Strategic design documents. | — | review |
| DDD-S4 | medium | A term with two meanings lives in two contexts under two names; no shared model reconciles them. | Glossaries, context maps and the models of different contexts. | — | review |
| DDD-S5 | low | A bounded context and a deployment unit coincide only when the design says why. | Topology of design documents and of the code. | — | review |
| DDD-S6 | medium | An external system's model enters a context only through an anticorruption layer or a published language. | Contexts that integrate an external system. | — | review |

## Tactical

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| DDD-T1 | high | A child entity changes only through its aggregate root: no `DbSet`, repository or handler writes it directly. | Entities inside an aggregate. Not to roots, value objects or read models. | — | review: writes to a child outside its root's methods. |
| DDD-T2 | high | An aggregate references another aggregate by id only: no navigation property, no containment. | References between aggregates, in the domain model and in its mappings. | — | architecture tests, or review |
| DDD-T3 | high | One transaction changes one aggregate. No transaction is shared across aggregates or modules. | Write paths: handlers, units of work, domain services, consumers. Not to the read side. | — | review: every commit changes one aggregate instance. |
| DDD-T4 | high | An effect on another aggregate travels as a domain event, stored in an outbox in the same transaction as the change that raised it, never as a direct call or a publish after the commit. | Effects that cross aggregates or modules. Not to changes inside one aggregate. | — | review |
| DDD-T5 | high | An aggregate lives in one module: one module maps its tables and writes it. | Persistence mappings and write paths across modules. | — | architecture tests, or review |
| DDD-T6 | medium | The concurrency token is on the root, and a change to any child bumps it. | Aggregates updated concurrently. | — | review |
| DDD-T7 | medium | Repositories exist for aggregate roots only. | Write-side persistence access. Not to the read side. | `persistence`: `repository` (one per root) or `dbcontext` (the module's context; the rule then applies to the sets it exposes). | review |
| DDD-T8 | medium | State is encapsulated: no public setters, collections exposed read-only, changes through behaviour methods that check the invariants and report a business failure in the one way the module has chosen (no mix of outcome styles within a module). | Aggregate roots and entities. Not to DTOs, commands or persistence models. | — | review |
| DDD-T9 | medium | Invariants are enforced inside the aggregate, not in handlers or services. | Invariants of one aggregate. Rules spanning aggregates: DDD-T13. | — | review |
| DDD-T10 | medium | A value object is immutable, compares by value and is mapped as a value (owned type, complex type or converter), not as an entity. | Value objects. | — | review |
| DDD-T11 | medium | Aggregate ids are strongly typed (one type per aggregate, with its persistence converter), so ids of different aggregates cannot be swapped. | Ids of aggregate roots and references to them. Not to ids of children inside one aggregate. | `ids`: `strongly-typed` or `primitive` (the rule does not apply). | review |
| DDD-T12 | medium | The read side projects straight into DTOs (or reads a read model); it does not hydrate aggregates or go through repositories. | Queries and read endpoints. Not to command handlers. | `read_side`: `projection` or `read-model`. | review |
| DDD-T13 | medium | A rule spanning several aggregates lives in a stateless domain service that changes at most one of them. | Rules that read more than one aggregate. | — | review |
| DDD-T14 | low | A status with behaviour (allowed transitions, per-state rules) is an Enumeration class that owns them. | Statuses with transitions or per-state rules. Not to plain labels. | `status`: `enumeration` or `enum` (a plain enum, with the transitions in the aggregate). | review |
