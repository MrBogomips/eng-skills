# Change rule catalog

Each rule has a stable identifier and a fixed severity. A plan follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*. A proposed decision waives nothing.

The *old form* is what goes: a column, a table, an operation, a message, a public function. Its *users* are whoever
works with it and is not released together with the change, the copy of the service still running included.

Severity: **high** a user stops or loses data when the change goes out; **medium** the old form stays for ever, or goes
while somebody still uses it; **low** costs time or clarity.

*Variants* names the key of the plan (`—`: none). *Verified by*: the check of [checks.md](checks.md), or the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| MIG-P1 | high | The old form is not removed, renamed or changed in place in the release that brings the new one, or in any release while it has users. | Whatever has a user. Not to a form with none, `way: one-step`, with the reason. Whether an API or a message breaks is API-C2, API-C4 and API-M2. | `way`, `why`, `removes` | check `planned-removals` for migrations; review: a rename in one step; a removal while the plan's `condition` was not seen. |
| MIG-P2 | high | Each phase has a way back that was tried, or says that it has none and what is lost. | Phases of a plan, and a branch that changes such a form with no plan. | the table *Phases* | review: a phase with no way back and no word on it; one that the version before cannot live with, such as a schema it refuses at start. |
| MIG-P3 | medium | An old form that stays has an owner, a date for its removal, and a condition that a person can look up. | Every old form kept beside a new one, also when only a mark in the code says so (`@Deprecated`, `[Obsolete]`, a comment). Examples of messages: API-M4. | `owner`, `remove_by`, `condition` | check `planned-removals` for plans; review: such a mark with no plan; a condition nobody can check; a date that is past. |
| MIG-P4 | high | While both forms live, what the old version writes the new one reads, and the reverse. | Phases `add` and `move`. | — | review: rows written by the old version after the copy of the existing ones, that the new form does not have; a column that must have a value and that the old version does not write. |
| MIG-P5 | medium | The plan names each user and what shows it, and says what is not known. | Plans in phases. | the table *Who uses the old form* | review: a user that the documents or the code show and the plan does not name. |
| MIG-K1 | medium | The plan and the code agree. | Projects with plans. | `phase`, `removes` | review: a phase the code is not in, when the defect falls under no other rule. |

A branch that changes an old form and has no plan is judged on what it does: one finding for each rule that it breaks.
The missing plan is not a finding of its own.

A review of a change cites only the rules of this catalog; the others are named to say where the method is: API in
`api-design`. Defects that were there before and have nothing to do with the change are one sentence under *Outside this
review*, and no finding.
