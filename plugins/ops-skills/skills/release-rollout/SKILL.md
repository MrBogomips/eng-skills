---
name: release-rollout
description: "Decides how a new version reaches its users: at once or in steps, canary or blue-green, the number that stops it, a tested rollback, and feature flags with owner and end date. Use when planning how to roll out a risky version, when a bad release hit everyone, when a rollback is missing or untested, when flags pile up or one is to be added or removed, or when reviewing or describing how releases reach users. Changes release scripts and flag code, adds CI checks, never releases. Not for pipelines or approvals (delivery), release notes, objectives (observability), or restoring data (resilience)."
metadata:
  minimum-model: Sonnet class or above
---

# Release rollout

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Puts on record, where a script can compare them, how versions reach their users, the number that stops one, when the way
back (the rollback) was last tried, and which feature flags exist and until when. The usual failures are a good plan for
one release that the next one does not find, and a rollback nobody ever ran.

**Never release, roll back or change a flag on a running system**, even when the commands are at hand: prepare them,
and leave them to a person, who sees the traffic and answers for it.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them in a change or a
review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this skill's
folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill release-rollout`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill release-rollout --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error
stopped it, `not_run` when it could not start. The mode is in the table below, on the first row that matches. If it
prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review what is there, with no change asked | `review` | section 6 |
| Describe what is there | `survey` | section 7 |
| Add, remove or clean up feature flags | `flags` | sections 1, 3, 4 and 5 |
| Decide how versions, or one version, reach users; repair the way back | `release` | sections 1, 2, 4 and 5 |

A request that covers both flags and a release takes sections 1 to 5, with both parts of the tailoring and all the
checks, under the mode `release`.

## 1. Tailoring

Read `.ops-skills/release-rollout.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, which then goes to
every check with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you do not know. When
there is none, create it from [assets/release-rollout.md](assets/release-rollout.md): keep its comments, which say what
each key means. Every value is an example: replace it, or take its key away. Write the part your mode works on and leave
the other part out. Tell the user. The file is committed with the project. Units of one repository that are released
apart, with their own strategy or flags, have a file each.

Figures and names the owner decides, such as the number that stops a release, come from the project's documents or
from the user. With nobody to ask, propose them, list their keys in `proposed`, and say so in the reply. Never propose a
measured fact, such as the usual value of a signal: leave its key out, and say who can measure it.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose `realizes`
names the rule and whose text says that it does not apply to the case. Read the project's accepted decisions on this
subject before you change anything.

## 2. Release

The tailoring holds what is true of every release: strategy, steps, signals, way back. What one version adds, such as
its dates and its commands, goes in a plan of its own, in the place the project uses for operations documents.

1. Read what a release and its rollback do today, the migrations of this version and the way each service reads flags,
   against OPS-L2, OPS-L8 and OPS-L9.
2. Choose the strategy by what the project has. A step is a server, or a share of users given by a flag, a store or a
   router. `canary` needs a signal that tells the new version apart and enough traffic to judge it; `blue-green`, a
   second set of servers. `direct` is right when few people use it or nobody could judge a part: write `why`.
3. For each signal, write one number that stops the release: the usual value does not reach it, and the traffic of the
   step can show it. When the project has a service objective for that measure, start from it. A step too small to show
   a failure proves nothing: say how many events it needs. Follow OPS-L4 on what is counted.
4. Change the scripts to follow the steps and OPS-L8. Changes to stored data follow OPS-R11 of `resilience`.
5. Try the scripts as far as you can here, with stand-ins for the servers, and say with what. Before the first run make
   sure that every command that reaches a server, such as `ssh`, `scp` or `psql`, resolves to its stand-in. `tried_on`
   holds only a trial of the real steps on real servers or a true copy of them. Until then it is null and the `release`
   check fails on OPS-L2: that failure is the right outcome. Report it, with who should make the trial and when. Where a
   version cannot be taken back, such as an app already on people's phones, the way back is the way a corrected version
   gets out: what does it, and when it was last tried.
6. When the request is about one version, write its plan: each step with its time, command, share of users and what must
   be true to go on; when to stop and what to run; what is done later, and by whom.

## 3. Flags

1. Find every way the code reads a flag, in every service, and what it gets for a flag that is missing. Fill `flags`
   in the tailoring. When the project's register has no owner or date, add the fields to it if its format allows, or
   keep the register in the tailoring file. When the flags live in a hosted service, `register` is an export of it that
   the CI job fetches, never a copy kept by hand.
2. Run the checks `flags` and `expired` with this skill's copy of the script, as in section 6. Act on the flags the
   request covers, all of them for a clean-up, and report the others. For each one, say what users get today, before
   you change anything:
   - **expired**: find which side runs in production, then remove the flag and the other side, together. When the
     project does not show which side runs, ask; with nobody to ask, leave it and name it in the reply.
   - **undeclared**: find the value the code gets today. Declare the flag with that value, so that nothing changes for
     users, and ask whether it is what they wanted. Look at how each service reads that value. Do not make the behaviour
     permanent, and do not switch it.
   - **unread**: ask its owner. With nobody to ask, leave it and name it in the reply.
3. A flag to add gets its register entry in the same change, off, with an owner and, unless it is a switch kept for
   good, a date. When nobody gives the owner or the date of a flag you declare, propose them, and name both in the reply
   as to be confirmed.
4. Say in which order the change goes out: the code that no longer reads a flag before the register that no longer has
   it, when the two can travel apart.

## 4. Checks in the project

Copy [scripts/rollout.py](scripts/rollout.py) to `.ops-skills/scripts/`, again when the project's copy has another
`VERSION`, and add the checks of your mode to CI as [references/checks.md](references/checks.md) says. Never write
another script that compares flags with the code, and do not make the release script refuse to run for an expired flag:
an urgent fix would wait for a clean-up.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List in `known`
only what the check still prints about things your change does not cover; never a finding of your own change.

## 5. Close a change

Run the checks of your mode and the project's tests; fix what your change broke and run them again. Then reply with:
first, what must not be run as it stands, such as a rollback that deletes the running version; what changed; the outcome
of each check (`passed`, `failed`, `not run` and why) with what its `notice:` lines say, as not verified; when the way
back was last tried, or that nobody has tried it, and who should; what users get today from a flag nobody declared; what
a person has to do by hand, with the role and the date you propose; what you proposed and what you assumed.

Offer the choices to the project's decision register, through the `adr` skill when it is installed. Without a register
they stay in the tailoring.

## 6. Review

Find the tailoring as section 1 says, and create nothing in the project. From its root, run the three checks with this
skill's copy, `python3 "${CLAUDE_SKILL_DIR}/scripts/rollout.py" <check>`, never the project's, which the change under
review can alter. With no tailoring, fill a draft in a temporary folder outside the project and pass it with
`--tailoring`. In the draft, write what the project does today and leave out what it does not say; never use `known`
there. Then hand the review to the `delivery-reviewer` agent with: scope `release-rollout`, the repository root, the
tailoring path (saying so when it is your draft), the decisions folder if any, the base ref if any, and the checks'
outputs, not your own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
Find the tailoring as section 1 says, and create nothing. A question about one part gets the header, that section and
"Coverage". The report is the reply. If users or data are at risk right now, add after it, below a horizontal line, one
sentence that says where and offers a review, with no advice on what to do about it.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A bakery's tills run on six machines. The strategy is `canary`: one till for a day, chosen among the busy ones, because
a quiet one would sell too little to show anything. Sales are counted by till, and failed ones by a counter that also
sees a till that does not answer; two in a hundred for ten minutes stop the release. The old script overwrote the only
copy of the previous version, so the new one keeps two. It was tried here on six empty folders: `tried_on` stays null,
the `release` check fails on OPS-L2, and the reply asks the shop lead to try it on the spare till before the first
release.
