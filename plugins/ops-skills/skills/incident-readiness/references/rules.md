# Incident readiness rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it, as its text says: a review reports only a waived case
under *Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not
a waiver.

Severity: **high** leaves harm going on with nobody called, or whoever is called with no way to act or with an
instruction that does harm; **medium** makes the response slower, wears out who is called, or lets the same incident
come back; **low** costs work without harm to users.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-4`: repetitive work done by a script; `—`:
none). *Variants* names the tailoring key of `.ops-skills/incident-readiness.md` (`—`: none). *Verified by* says how:
`check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-I1 | high | Every alarm that wakes a person has a runbook, and what the runbook names exists: commands, services, files. | Alarms that call a person at any hour. | `alarms` | check `runbooks`; review: a command, a service or a file the repository does not have; a repair that an earlier incident showed not to work. | EFF-4 |
| OPS-I2 | medium | A runbook carries the date of its last trial, by whom and on what, and the trial is recent. A trial is made on a spare or a copy; steps that cannot be run safely are read through, and a real use counts. | Runbooks of OPS-I1. | `runbooks` | check `due`; review: a runbook changed after its trial in the steps it tried. | EFF-4 |
| OPS-I3 | medium | Every action that follows an incident has an owner, a date and a way to tell that it worked, and is done by then or given a new date. | Analyses of incidents. | `actions` | checks `actions` and `due`; review: an action with no way to tell that it worked, or that asks people to pay attention and changes nothing; one marked done with nothing that shows it; actions outside a table, unless each links an item of the project's tracker that holds the owner and the date. | EFF-4 |
| OPS-I4 | high | The way from an alarm to a person is tried on a regular basis, and its failure reaches somebody by another way. A second person is called when the first does not answer, or the project says that there is none. | Every project whose alarms call a person. | `paging` | check `due`; review: any link of the way whose failure nobody would see; nobody named for when the first person does not answer. | EFF-4 |
| OPS-I5 | high | An alarm goes off also when what feeds it stops. | Alarms of OPS-I1. | — | review: an expression on a measure written by the very service whose stop it should show, with no rule for a missing measure. | — |
| OPS-I6 | medium | An alarm wakes a person only for what cannot wait until the morning. | Alarms of OPS-I1. | `alarms.wakes` | review: an alarm that wakes for something the project's documents say can wait. | — |
| OPS-I7 | medium | A declared scale says which incidents are serious, who is told and how soon. | Every project with users. | `severities` | review: no scale, or one with no example, no one to tell or no time. | — |
| OPS-I8 | medium | An analysis gives the source of each event, one time zone, causes in what the system allowed and not in a person, and what is still unknown. | Analyses of incidents. An incident with loss for users and no analysis is a finding of this rule. | — | review: an event or a cause without a source; times of two zones mixed; a person's mistake as the cause. | — |
| OPS-I9 | high | A step that destroys data, or repeats something already sent, says so before its command. | Runbooks, and the scripts they or the alarms' readers would reach for. | — | review: a destructive command with no warning beside it. | — |
| OPS-I10 | low | A runbook answers an alarm that exists, or says who calls for it. | Runbooks. | — | review: a runbook that names an alarm no rule has. | — |

Which alarms to have, and on which objectives, belongs to `observability` (OPS-O7 to OPS-O9): a review of this subject
does not report a missing alarm, except the one that OPS-I5 asks for. Restoring data belongs to `resilience`, and
taking a version back is OPS-L2 of `release-rollout`: here a runbook only has to name the right script.
