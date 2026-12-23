# Release rollout rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it, as its text says: a review reports only a waived case
under *Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not
a waiver.

Severity: **high** lets a bad version reach everyone, or stay; **medium** lets it go unseen, or lets users get something
nobody decided; **low** costs work without harm to users. No rule has the last one today.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-4`: repetitive work done by a script; `—`:
none). *Variants* names the tailoring key of `.ops-skills/release-rollout.md` (`—`: none). *Verified by* says how:
`check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-L1 | high | A release in steps has a declared number that stops it, a time over which it is measured, and a person who can stop it without asking. | Every strategy but `direct`. | `stop`, `decides` | check `release`; review: a number the usual value already passes, or that the traffic of the step cannot show; a signal the scripts and the alerts do not hold. | EFF-4 |
| OPS-L2 | high | The way back works and was tried recently: something keeps the previous version, it runs on the data the new one leaves, and somebody took these very steps on real servers or a true copy of them. | Every strategy. Where a version can only go forward, the way back is the way a corrected one gets out. | `way_back`, `try_every_days` | check `release`; review: a script that restores what nothing saved or deletes the running version first; a migration that removes what the previous version reads; evidence that does not show the trial. | EFF-4 |
| OPS-L3 | medium | The way versions reach users is a declared choice: who gets it first, for how long, and why everyone at once when it is so. | Every project with users. | `strategy`, `steps`, `why` | check `release`; review: scripts that do something else than what is declared. | EFF-4 |
| OPS-L4 | medium | The signals see the new version apart from the old one, and count what fails before it is counted: errors thrown, requests nobody answered. | Signals of OPS-L1. With no declared signal, the measures the project uses to judge a release. | `stop.measure` | review: a counter with no version, server or group; a counter reached only when nothing throws. | — |
| OPS-L5 | medium | A temporary flag has an owner and a date, and is gone by then. | Feature flags. A switch kept for good has an owner only. | `flags.kind`, `flags.temporary`, `flags.permanent` | checks `flags` and `expired` | EFF-4 |
| OPS-L6 | medium | The register and the code hold the same flags, and a flag that is missing gives the same answer in every service: the behaviour from before the flag. | Feature flags. | `flags.register`, `flags.calls` | check `flags`; review: what each reader returns for an unknown flag or a file it cannot read; a value one of the readers does not understand. | EFF-4 |
| OPS-L7 | medium | A flag given to a part of the users gives each of them the same answer every time. | Flags with a percentage or a group. | — | review: a draw at each request; a share computed on something that changes. | — |
| OPS-L8 | high | A step that fails stops the release, and the release says so: it never reports success over a server left behind. | Release and rollback scripts, and the jobs that run them. | — | review: failures lost in the background or in a pipe; a check that passes when one of two services is up, or with the old version still running. | — |
| OPS-L9 | medium | While a flag exists, both its sides work on the data as it is now; it leaves with the side of the code that loses. | Feature flags, above all those a release relies on to go back. | — | review: a side that reads a column no longer there; a flag removed from the register and still read, or code with no flag left to reach it. | — |

How a change is built, approved and promoted belongs to `delivery`. Changing stored data in steps is OPS-R11 of
`resilience`: a review of this
subject reports a migration that breaks the running version or the way back once, as OPS-L2, and names OPS-R11. A
migration whose failure does not stop the release is a finding of OPS-L8 here. Objectives and alerts belong to
`observability`: here they are used, not defined.
