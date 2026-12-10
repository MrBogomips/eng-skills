# Clean architecture rule catalogue

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. An accepted ADR whose
`realizes` lists a rule adopts, specialises or waives it: then the ADR governs, and a review reports the case under
*Waived by the project* instead of as a finding. A proposed ADR waives nothing. The tailoring file chooses forms
and variants, never waivers.

Where a principle belongs to the domain model, the `ddd-architect` catalogue owns it (`DDD-` IDs) and a rule here
cites it instead of repeating it: one defect, one finding.

Severity: **high** breaks consistency or correctness at runtime; **medium** lets a later change break it;
**low** costs clarity or maintenance.

Fields: *Applies to* says where the rule applies and where it does not; *Variants* names the tailoring key and
the values that switch it (`—`: none); *Verified by* says how it is checked: `review` is the reviewer's reading,
with the criterion when the rule text does not already give it; `architecture tests` when the project has them.
Architecture tests are code, not the model's reading (EFF-4): they run with the unit tests, selected by the same
change scope (EFF-1), and in full on the integration branch.

## Dependency rule

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| CA-D1 | medium | The domain depends on nothing outside itself: no persistence attributes or types, no web or infrastructure types in domain classes. | Domain classes. With `domain_model: no`, the classes that hold the business rules. | — | architecture tests, or review |
| CA-D2 | medium | The application layer depends on abstractions only: no database driver error codes, ORM exceptions or concrete clients; infrastructure translates them into outcomes the application owns. | Handlers, application services, consumers. Not to infrastructure adapters. | — | review: driver or ORM types in application code. |
| CA-D3 | medium | An external system is reached through a port the application owns, implemented by an adapter in infrastructure. | Calls to systems outside the process: mail, payment, storage, other services. Not to the module's own database. | — | review |
| CA-D4 | low | Layer dependencies inside a module are checked by architecture tests, not only the edges between modules. Realizes EFF-4. | Projects with more than one layer per module. | — | review: the architecture tests cover layers. |

## Application layer

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| CA-A1 | medium | The unit of work owns the transaction: a handler never opens a transaction or saves by itself. Its scope follows DDD-T3. | Command handlers and consumers that write. Not to queries. | — | review |
| CA-A2 | medium | Cross-cutting concerns (authorization, validation, logging of outcomes, transaction, retry) run in the pipeline around handlers, not inline in each handler. | Handlers behind a dispatcher. Code without a dispatcher: the gap is reported, not a finding per handler. | — | review |
| CA-A3 | medium | A command changes state and returns at most an identifier and an outcome; what the caller shows next comes from a query (read side: DDD-T12). | Commands and their handlers. Not to queries. | — | review |
| CA-A4 | medium | A domain decision lives in the domain (aggregate, DDD-T9, or stateless domain service, DDD-T13); an application service loads, calls and saves, and never decides from what it reads in the store. | Business decisions taken in application code. | `domain_model`: `yes` (aggregate or domain service) or `no` (one domain-level function or class). | review |
| CA-A5 | high | A consumer of at-least-once messages is idempotent: an inbox or a deduplication key, checked in the same transaction as the effect. | Consumers of messages delivered at least once. Not to in-process calls. | — | review |
| CA-A6 | medium | A process spanning modules with steps that can fail is a process manager or saga with compensation, not a chain of commits. | Processes across modules or services. Not to one transaction in one module. | — | review |
| CA-A7 | low | A query predicate used in several places has one owner (specification or query object). | Predicates repeated in two places or more. | — | review |
| CA-A8 | low | Creation that takes several steps or sources lives in a factory (a factory method on the aggregate or a factory), not in the handler. | Creation with several steps or sources. Not to a plain constructor call. | `domain_model`: `yes` (factory method on the aggregate or factory) or `no` (factory class). | review |

## SOLID

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| CA-P1 | medium | A class or handler has one reason to change: transaction, retry, error translation and orchestration of several aggregates in one handler are split. | Handlers, services and classes of the application layer. | — | review |
| CA-P2 | medium | A variation by type has one owner (polymorphism, a strategy, one table): no `switch` on the same type in several places. | A `switch` or `if` chain on the same type in two places or more. | — | review |
| CA-P3 | medium | A subtype honours the contract of its base: no override that throws or narrows what callers rely on. | Subtypes and interface implementations. | — | review |
| CA-P4 | low | No client depends on members it does not use: no implementations left as `NotImplemented`. | Interfaces and their implementations. | — | review |
| CA-P5 | medium | Policy does not create its details: no `new` of connections, clients or mailers inside services and handlers. A detail that reaches an external system is CA-D3, not a second finding here. | Services and handlers. Not to the composition root or factories. | — | review |

## Hygiene

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| CA-X1 | low | A mechanism declared and never used (event infrastructure nothing raises, an interface nothing calls) is either wired or removed. | Infrastructure and abstractions of the scope. | — | review |
