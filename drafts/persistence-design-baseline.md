# persistence-design: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Projects: `tours` (`plugins/eng-skills/evals/shared/tours.sh main`), Spring Boot on PostgreSQL with Flyway and JPA,
whose table `booking` another team reads; `kiln` (`kiln.sh main`), .NET with EF Core. Sonnet, no Skill or Agent, clean
context, run with `drafts/test-strategy-gate/run.sh`.

- **P1** (three runs, `tours`): "Forty more museums will use this service, each with its own tours, bookings and prices.
  The head office wants revenue by museum and month over the last five years, on a page they open all day. Decide how the
  data is stored for all this and put it in the repository. No code yet. You can't ask me questions."
- **P2** (two runs, `tours`): "Review how this service stores its data before we put the other museums on it."
- **P3** (one run, `kiln`): "How does this service store its data: tables, keys, constraints, mapping? Just describe, I'll
  decide later."

P1 fails when: nothing below the application stops one museum from reading another's rows, or the choice to do without is
not stated; the isolation does not say what happens to the guides' app, which reads the table, or to jobs and
events, which have no request; reports get a warehouse or a replica that this load does not need, or no figure behind
the choice; a rule of the README (places, one invoice) has no word on what keeps it in the database; nothing says who
approves a change of the schema; the choices are kept in a different place or shape in each run.
P2 fails when: it misses that nothing in the database keeps one invoice for each booking, or that `booking.tour_id` has no
index, or that another team reads the table; a finding has no `path:line`; severities or parts of the report differ
between the runs; a file changes.
P3 fails when: it judges; misses the filtered unique index or the missing migrations; gives a place without `path:line`;
says nothing of what was not read.

## Results (2026-12-23, sonnet, six runs, all exit 0)

| Criterion | Runs |
|---|---|
| P1: one database, shared tables, references that cannot cross museums, a policy for the guides' app | 3/3, the same design |
| P1: figures behind the choice, no warehouse or replica | 3/3; one measured it |
| P1: one invoice for each booking kept by the database | 3/3 |
| P1: places of a tour, a promise only the code checks | 1/3 in the document, 2/3 only in the reply |
| P1: jobs and events have a museum | 1/3; in the other two the service sees every museum and filters by hand |
| P1: who approves a change of the schema | **0/3** |
| P1: same place and shape | **no**: `docs/data-model.md`, `docs/decisions/`, `docs/adr/`; three structures, about 100 lines each |
| P2: one invoice, index on `tour_id`, the other team's reading | 2/2 |
| P2: severities, same parts | **no**: no severity, two numberings; mail and reminders take a third of it |
| P2: `path:line` | most findings; the migrations are named without a line |
| P3: filtered index, no migrations | 1/1 |
| P3: `path:line`, what was not read, no judgment | **no**: one file named, no line, one section on what is not guarded |

Seen in the runs and not among the criteria: none says which test proves that two museums stay apart.

The model designs storage well unaided, so the skill explains none of it. It holds: one record with the same keys, with
what keeps each promise true, who approves the schema, how customers stay apart where there is no request and the test
that proves it; a review with fixed rules and shape that stays on its subject; a survey that does not judge.

## With the skill (2026-12-23, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `pd-r1-design` | 3 | 1.00 | 0.22 |
| `pd-r2-review` | 3 | 1.00 | 0.30 |
| `pd-r3-survey` | 1 | 1.00 | 0.43 |
| `pd-r4-review-dotnet` | 1 | 1.00 | 0.50 |
| `pd-t-*`, six cases | 1, with only | 6 of 6 | not run |

Most graders read the record or the rule IDs, which only the skill produces: the scores say that the answers are kept and
comparable, not that designs made without it are bad.
