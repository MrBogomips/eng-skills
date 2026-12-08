# Tactical patterns

One file per pattern: the **contract** (what any implementation must guarantee, tied to the catalogue rules),
the **minimal shape** per stack (signatures only), and the **local choices** a project makes. None of these is
a binding implementation: the project's choices, recorded under *Pattern choices* in its tailoring file, decide
the form. A design follows the contract; a review checks the contract, never the form.

The file name without `.md` is the pattern's identifier (`repository`, `pipeline-behaviour`): audit rows and
the project's pattern reference files (see the skill's `assets/pattern-reference.md`) use it as their key. Each
card opens with where the pattern applies.

| Pattern | File | Rules |
|---|---|---|
| Aggregate root and entity | [aggregate.md](aggregate.md) | DDD-T1, T6, T8, T9 |
| Value object | [value-object.md](value-object.md) | DDD-T10 |
| Strongly typed id | [strongly-typed-id.md](strongly-typed-id.md) | DDD-T11 |
| Enumeration | [enumeration.md](enumeration.md) | DDD-T14 |
| Operation outcome | [operation-outcome.md](operation-outcome.md) | DDD-T8 |
| Domain event and outbox | [domain-event.md](domain-event.md) | DDD-T3, T4 |
| Repository | [repository.md](repository.md) | DDD-T7 |
| Domain service | [domain-service.md](domain-service.md) | DDD-T13 |
| Read side (CQRS) | [read-side.md](read-side.md) | DDD-T12 |
| Architecture tests | [architecture-tests.md](architecture-tests.md) | DDD-T2, T5 |

A stack without a shape in these files still follows the contract. The shapes here are .NET; a second stack
puts its shapes in its own reference (`references/stacks/<stack>.md`), so that a run loads only its stack.
