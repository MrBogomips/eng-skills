# Clean architecture rule catalogue

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. A project ADR may
adopt, specialise or waive a rule: then the ADR governs, and a finding cites it instead of reporting the rule as
broken. The tailoring file chooses forms, never waivers.

Where a principle belongs to the domain model, the `ddd-architect` catalogue owns it (`DDD-` IDs) and a rule here
cites it instead of repeating it: one defect, one finding.

Severity: **high** breaks consistency or correctness at runtime; **medium** lets a later change break it;
**low** costs clarity or maintenance.

## Dependency rule

| ID | Severity | Rule |
|---|---|---|
| CA-D1 | medium | The domain depends on nothing outside itself: no persistence attributes or types, no web or infrastructure types in domain classes. |
| CA-D2 | medium | The application layer depends on abstractions only: no database driver error codes, ORM exceptions or concrete clients; infrastructure translates them into outcomes the application owns. |
| CA-D3 | medium | An external system is reached through a port the application owns, implemented by an adapter in infrastructure. |
| CA-D4 | low | Layer dependencies inside a module are checked by architecture tests, not only the edges between modules. |

## Application layer

| ID | Severity | Rule |
|---|---|---|
| CA-A1 | medium | The unit of work owns the transaction: a handler never opens a transaction or saves by itself. Its scope follows DDD-T3. |
| CA-A2 | medium | Cross-cutting concerns (authorization, validation, logging of outcomes, transaction, retry) run in the pipeline around handlers, not inline in each handler. |
| CA-A3 | medium | A command changes state and returns at most an identifier and an outcome; what the caller shows next comes from a query (read side: DDD-T12). |
| CA-A4 | medium | A domain decision lives in the domain (aggregate, DDD-T9, or stateless domain service, DDD-T13); an application service loads, calls and saves, and never decides from what it reads in the store. |
| CA-A5 | high | A consumer of at-least-once messages is idempotent: an inbox or a deduplication key, checked in the same transaction as the effect. |
| CA-A6 | medium | A process spanning modules with steps that can fail is a process manager or saga with compensation, not a chain of commits. |
| CA-A7 | low | A query predicate used in several places has one owner (specification or query object). |
| CA-A8 | low | Creation that takes several steps or sources lives in a factory (a factory method on the aggregate or a factory), not in the handler. |

## SOLID

| ID | Severity | Rule |
|---|---|---|
| CA-P1 | medium | A class or handler has one reason to change: transaction, retry, error translation and orchestration of several aggregates in one handler are split. |
| CA-P2 | medium | A variation by type has one owner (polymorphism, a strategy, one table): no `switch` on the same type in several places. |
| CA-P3 | medium | A subtype honours the contract of its base: no override that throws or narrows what callers rely on. |
| CA-P4 | low | No client depends on members it does not use: no implementations left as `NotImplemented`. |
| CA-P5 | medium | Policy does not create its details: no `new` of connections, clients or mailers inside services and handlers. A detail that reaches an external system is CA-D3, not a second finding here. |

## Hygiene

| ID | Severity | Rule |
|---|---|---|
| CA-X1 | low | A mechanism declared and never used (event infrastructure nothing raises, an interface nothing calls) is either wired or removed. |
