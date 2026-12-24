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
| MIG-P1 | high | The old form is not removed, renamed or changed in place in the release that brings the new one, or in any release while it has users. | Whatever has a user. Not to a form with none, `way: one-step`, with the reason. An operation or a message that has users is here too: name API-C2, API-C4 or API-M2 in the text. | `way`, `condition` | review: a rename in one step; a view, a column, an operation or a function that goes while something still uses it; a removal while the plan's `condition` was not seen. |
| MIG-P2 | high | Each phase can be taken back, or the plan says that it cannot and what is lost. | Phases of a plan, and a branch that changes such a form with no plan. | the table *Phases* | review: a phase that the version before cannot live with, such as a schema it refuses at start or a column it still writes, with no word on it. |
| MIG-P3 | medium | An old form that stays has an owner, a date for its removal, and a condition that a person can look up; a change in one step says why one is enough. | Every old form kept beside a new one, also when only a mark in the code says so (`@Deprecated`, `[Obsolete]`, a comment). Not to the old forms of a message, which are API-M4, nor to two versions whose users are all released together with the change, which are LEG-P1. | `owner`, `remove_by`, `condition`, `why` | check `planned-removals` for plans; review: such a mark with no plan; a condition nobody can check; a date that is past. |
| MIG-P4 | high | While both forms live, what the old version writes the new one reads, and the reverse. | Every phase, the removal included: when the old form is dropped, no running version reads or writes it any more. | — | review: code that stops using a column in the same release that drops it; rows written by the old version after the copy of the existing ones, that the new form does not have; a column that must have a value and that the old version does not write; an old column that must have a value and that the new version no longer writes; an old form that the code stops writing while another user still reads it. |
| MIG-P5 | medium | The plan names each user and what shows it, and says what is not known. | Plans in phases. | the table *Who uses the old form* | review: a user that the documents or the code show and the plan does not name. |
| MIG-P6 | medium | A migration that removes or changes a table or a column in place is named by a plan older than the branch, or by one in one step. | Projects with the tailoring. Without it, nothing. | `removes` | check `planned-removals`. When MIG-P1 holds for the same line, write one finding, MIG-P1, and name this one in it. |
| MIG-P7 | medium | The way back of a phase was tried before it goes out, or the plan says who tries it and by when. | Plans in phases. | the table *Phases* | review: a way back with neither. |
| MIG-K1 | medium | The plan and the code agree. | Projects with plans. | `phase`, `removes` | review: a phase the code is not in, when the defect falls under no other rule. |

A branch that changes an old form and has no plan is judged on what it does: one finding for each rule that it breaks.
The missing plan is not a finding of its own, unless the check reports it (MIG-P6).

A review of a change cites only the rules of this catalog; the others are named to say where the method is: API in
`api-design`. What has nothing to do with a change of this kind is one sentence under *Outside this review*, and no finding. An old form of before the branch, with a defect of this catalog, goes under *Already there*.
