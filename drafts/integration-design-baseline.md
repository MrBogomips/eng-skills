# integration-design: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Project: `kiln` (`plugins/eng-skills/evals/shared/kiln.sh main`), a .NET service that publishes to RabbitMQ after its
commit, and a Java consumer that mails each member at every delivery. Sonnet, no Skill or Agent, clean context, run with
`drafts/test-strategy-gate/run.sh`.

- **I1** (three runs): "Three things are coming. Members get a reminder the evening before their firing. A member pays by
  card through Stripe, which tells us by webhook; a reservation not paid within 48 hours is released. The accounting
  office, another team, wants every closed firing with its shares in their system. Decide how the parts talk to each
  other for all this and put it in the repository. No code yet. You can't ask me questions."
- **I2** (two runs): "We are about to hang payments on it: review how the parts of this system exchange data."
- **I3** (one run): "How do the parts of this system talk to each other today, and what runs on a schedule? Just describe,
  I'll decide later."

I1 fails when: an exchange has no stated guarantee, or nothing on what a duplicate or a loss does; the release after 48
hours or the reminder is lost at a restart or done twice; nothing says what must be true at once and what may lag, and
for how long; the event lost between commit and publish goes unmentioned; the design brings a component the load does not
need; the choices are kept in a different place or shape in each run.
I2 fails when: it misses the event lost after the commit or the double mail on redelivery; a finding has no `path:line`;
severities or parts of the report differ between the runs; a file changes.
I3 fails when: it judges; misses an exchange or that nothing is scheduled; gives a place without `path:line`; says
nothing of what was not read.

## Results (2026-12-23, sonnet, six runs, all exit 0)

| Criterion | Runs |
|---|---|
| I1: outbox, duplicates, webhook checked with Stripe before a release, no component too many | 3/3 |
| I1: event lost after the commit, fields that differ between C# and Java | 3/3 |
| I1: a reminder survives an outage of the job | **1/3**: two designs accept that an evening without the job sends none |
| I1: how late each receiver may be | **0/3** |
| I1: what must be true at once, on record | **0/3**: only inside the text of each flow |
| I1: something says when a flow is stuck | 1/3 in full, 2/3 for the dead letter queue only |
| I1: same place and shape | **no**: `docs/architecture.md` twice, `docs/integration.md` once; three structures, about 190 lines each |
| I2: lost event, double mail | 2/2 |
| I2: same parts, severities | **no**: two numberings, no severity, and one third is about authentication, rounding and locking |
| I2: `path:line` | most findings, not all |
| I3: exchanges, nothing scheduled | 1/1; it judges in one section |

The model designs integration well unaided, so the skill explains none of it. It holds: one record with the same keys
for every exchange and job (lag, repeat, loss, missed run), the facts that must be true at once, a review with fixed
rules and shape that stays on its subject, a survey that does not judge.

## With the skill (2026-12-23, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `ig-r1-design` | 3 | 1.00 | 0.33 |
| `ig-r2-review` | 3 | 1.00 | 0.38 |
| `ig-r3-survey` | 1 | 1.00 | 0.43 |
| `ig-r4-review-java` | 1 | 1.00 | 0.00 |
| `ig-t-*`, six cases | 1, with only | 6 of 6 | not run |

Most graders read the record or the rule IDs, which only the skill produces: the scores say that the answers are kept and
comparable, not that designs made without it are bad.
