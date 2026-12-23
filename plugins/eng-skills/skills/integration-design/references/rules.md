# Integration rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*. A proposed decision waives nothing.

Severity: **high** data or money lost, doubled or wrong, with nobody told; **medium** a later change or an outage makes
it so; **low** costs time or clarity.

*Variants* names the tailoring key of `.eng-skills/integration-design.md` (`—`: none). *Verified by*: the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| INT-E1 | high | A change and what tells others about it cannot part: what is sent is stored with the change, or the receiver finds by itself what it missed. | Exchanges between processes or systems. Not to effects inside one process: DDD-T4. | `exchanges[].how`, `lost` | review: a publish or a call after the commit, or before it; no confirmation from the broker; a message no queue takes; a consumer that acknowledges before it is done; an event listener in memory after the commit, or a store of events nobody publishes again; a webhook that is the only way to know. |
| INT-E2 | high | A repeat changes nothing: the receiver recognizes what it has already done. | Webhooks, files, polled data, calls that are tried again. Consumers of messages: CA-A5. Requests to the project's own API: API-S5. | `exchanges[].repeat` | review: a second delivery that charges, sends, adds or creates again; a key made anew at each attempt. |
| INT-E3 | medium | Where an older message that arrives late would change the outcome, it is recognized. | Exchanges that carry a state or its changes. Not to facts that never change. | `delivery`, `exchanges[].order` | review: the last to arrive wins; order taken for granted with several consumers or after a retry. |
| INT-E4 | medium | Whatever may lag has a limit, and somebody is told when it is passed. | Every exchange that is not a call, every job, dead letters included. | `lag`, `alarm` | review: an entry with no limit; a queue of failed messages, or a job that stops, that nobody would notice. |
| INT-E5 | high | What must be true at the same moment is changed in one transaction, by one owner. | The facts in `together` or, without a record, what the project's documents promise as one. A process of several steps with compensation: CA-A6. | `consistency`, `together` | review: such a fact changed by two calls, two transactions or two databases. |
| INT-E6 | medium | Nobody waits for what they do not need: a request does not call, while the user waits, a system whose answer does not change the reply. | Calls made while serving a request. | `style` | review: a mail, a notice or an export sent inside the request. |
| INT-E7 | medium | A system takes another's data through what that one offers, never from its tables. | Parts with separate owners or releases. Modules of one process: DDD-T5. | — | review: a connection, a view or a query on the schema of another system. |
| INT-J1 | high | A run that did not happen is made up: what is due is read from stored state, not from a timer in memory or from the exact hour. | Scheduled jobs, delayed work, deadlines. | `scheduler`, `jobs[].missed` | review: a timer started by the request; a window of time after which the work is dropped; a query on "today" that skips yesterday. |
| INT-J2 | high | Two runs at once, or a run started again halfway, do not do the work twice. | Scheduled jobs and delayed work, also when only one copy runs today. | `jobs[].twice` | review: an effect outside the database with no mark, no lock and no key; a mark written in another transaction. |

Findings of a review can also cite CA-A5, CA-A6 and CA-D3 (`clean-architecture`) and DDD-T4 (`ddd-architect`), with the
severity of their own catalog. The fields of a message are of `api-design`; a component too big for its load is of
`design-simplifier` (SIM-P2). Permissions, calculations and locks inside one database are not integration: one sentence
under *Outside this review*, and no finding.
