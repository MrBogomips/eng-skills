# Integration rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*. A proposed decision waives nothing.

The *record* is the tailoring file, `.eng-skills/integration-design.md`.

Severity: **high** data or money lost, doubled or wrong, with nobody told; **medium** a later change or an outage makes
it so; **low** costs time or clarity.

*Variants* names the tailoring key of `.eng-skills/integration-design.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| INT-E1 | high | The news of a change cannot be lost: it is stored with the change, or the receiver finds by itself what it missed. | Exchanges that tell another part of a change already made, events between modules included (with a domain model, as DDD-T4 says). Not to a call whose answer the caller needs and stores. | `exchanges[].how`, `lost` | review: news sent outside the transaction with no stored copy, and no way to catch up; no confirmation from the broker, or a message no queue takes; a consumer that acknowledges before it is done; a listener in memory after the commit; a store of events that nobody publishes again. |
| INT-E2 | high | A repeat changes nothing: the receiver recognizes what it has already done. | What the receiver does: messages (as CA-A5 says), webhooks, files, polled data. Not to how often a caller tries again. | `exchanges[].repeat` | review: a second delivery that charges, sends, adds or creates again. |
| INT-E3 | medium | Where an older message that arrives late would change the outcome, it is recognized. | Exchanges that carry a state or its changes. Not to facts that never change. | `exchanges[].order` | review: the last to arrive wins; order taken for granted with several consumers or after a retry. |
| INT-E4 | medium | Whatever may lag has a limit on record, with the condition that shows it is passed. | Every exchange that is not a call, and every job. | `lag`, `alarm` | review: an entry without them. Without a record it is a question, not a finding. Whether an alarm exists outside the repository is a question, not a finding. |
| INT-E5 | high | What must be true at the same moment is changed in one transaction, by one owner. | The facts in `together` or, without a record, what the project's documents promise as one. With a domain model an entry is about one aggregate (DDD-T3): facts that span two are a question for the user. Steps with compensation: CA-A6. | `together` | review: such a fact changed by two calls, two transactions or two databases. |
| INT-E6 | medium | Nobody waits for what they do not need: a request does not wait for another system whose answer does not change the reply. | Calls to other systems made while serving a request. Not to what the reply carries, nor to putting a message in a queue. | — | review: a remote call made before the reply, whose result the reply does not use. The correction uses what the project already runs. |
| INT-E7 | medium | A system takes another's data through what that one offers. | Parts that the project's documents give to different owners or releases. Modules of one process: DDD-T5. A view or a copy published for others is an offer. | — | review: a read or a write of tables the owner did not offer. When the owner is not known, a question. |
| INT-J1 | high | A run that did not happen is made up: a run finds what is due in stored state, not by the clock alone. | Scheduled jobs, delayed work, deadlines. Not to work that loses its use: `missed` says so, with the reason. | `jobs[].missed` | review: work held only in a timer in memory; a query on "today" or "tomorrow" that never looks back, with no reason on record. |
| INT-J2 | high | Two runs at once, or a run started again halfway, do not do the work twice. | Scheduled jobs and long work, also when one copy runs today. | `jobs[].twice`, `resumes` | review: nothing taken before the effect: no conditional update or unique key for each item, no row lock, no lock for the whole run. What is taken is committed with the effect or, when no transaction covers the effect, expires, so that a run stopped halfway is taken up again. A mark written after the effect covers a restart, not two copies. |
| INT-R1 | medium | The record and the code agree: every exchange and job has an entry, and a `built` one says what the code does. | Projects with a record. | `exchanges`, `jobs` | review: an exchange or a job with no entry; an entry the code contradicts, when the defect falls under no other rule. |

A review of integration cites only the rules of this catalog; the others are named to say where the method is: CA in
`clean-architecture`, DDD in `ddd-architect`. The fields
of a message are of `api-design`, a component too big for its load of `design-simplifier` (SIM-P2). Permissions,
calculations and locks inside one database are not integration: one sentence under *Outside this review*, and no finding.
