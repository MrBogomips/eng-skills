---
name: safe-migration
description: "Plans how something that others use is changed or removed while the system runs: a column, a table, an API operation, a message, a public function. In one step or in phases, who still uses the old form, when it goes and who removes it. Use when renaming, retyping, dropping, replacing or deprecating such a thing, when a branch does it, or when asked what is half migrated. Adds a tailoring file, `.eng-skills/safe-migration.md`, one plan for each change and a check for CI. Not for choosing a database (persistence-design), API contract checks (api-design), or refactoring inside one module."
metadata:
  minimum-model: Sonnet class or above
---

# Safe migration

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already know how to add the new form, keep both alive and remove the old one later. What goes missing is the end:
the removal is left to a note with no date and no owner, nothing stops it from going out too early, and the steps that
cannot be taken back are not named. This skill keeps one plan for each change, and a check that reads it.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): follow them in a plan, cite
them in a review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this
skill's folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill safe-migration`. If it prints a
time, call the same script before the final reply, for whatever reason: `end --skill safe-migration --started <that
time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review a branch or a plan that changes such a thing | `review` | section 3 |
| Say what is half done, deprecated or overdue | `survey` | section 4 |
| Change, replace, deprecate or remove it, or take a plan to its next phase | `design` | sections 1 and 2 |

## 1. The tailoring

Read `.eng-skills/safe-migration.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the keys
of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/tailoring.md](assets/tailoring.md) with the project's own values, and tell the user. The file is
committed with the project.

A question, such as whether a column can go, is answered first, from what uses it; the plan is then offered, and nothing
is written.

The project runs its own copy of [scripts/change_plans.py](scripts/change_plans.py), as
[references/checks.md](references/checks.md) says: add it, or replace an older one. When the project has CI, show the
step as a diff and apply it on the user's yes; when nobody can answer, or there is no CI, give the step in the reply.

The tailoring never waives a rule. A waiver is an accepted decision whose `realizes` names the rule and whose text
allows what the rule forbids.

## 2. Plan and first phase

1. Find who uses the old form: the code, the copy of the service that still runs during a release, other systems and
   teams the documents name, reports, scripts, stored data and messages waiting in a queue; and, when the project has
   them, `readers` in `.eng-skills/persistence-design.md` and `exchanges` in `.eng-skills/integration-design.md`. Write
   each one in the plan with the place that shows it. What the repository cannot show is written as not known, with who
   can tell.
2. Choose the way. `one-step` only when nothing outside the change uses the old form at the moment of the release: no
   copy of the old version running, no other reader. `why` says how you know. Otherwise `phased`.
3. Write the plan from [assets/plan.md](assets/plan.md), in the folder `plans`, one file for each change. `condition` is
   something a person can look up, a query, a log or a version in use, not "when everybody has moved". `remove_by` is a
   date and `owner` a person or a team: ask for both. When nobody can answer, choose, name them in `proposed`, and say
   so. The date leaves the slowest user the time for a release.
4. For each phase the plan says how to go back, and how that was tried or who tries it before the phase goes out; or
   `none`, and what is lost. Never write that something was tried when it was not. Dropping a column or a
   table has no way back but a backup: how it is made and restored is for `resilience`, of the `ops-skills` plugin, if
   installed.
5. In a phase the old and the new version work together, in both directions: what one writes, the other reads. Say which
   part keeps the two forms equal, and when the rows already there are copied. In `move` the order is: the other users
   leave; `condition` is seen; an old column that must have a value accepts an empty one; then the code stops reading
   and writing it. `remove` holds only the drop, once no older copy runs. With EF Core the drop is generated as soon as
   the property leaves the model: take it out of that migration and keep it for `remove`.
6. When the user asked for the change, do the first phase only, in code and migrations, with its tests. The removal is
   not written in the migrations folder: a tool would run it with this release. Its text goes in the plan. In one step
   the removal is the change: write it now, and name its migration in `removes`.
7. To take a plan to its next phase, check its `condition` first and write in the plan what you saw. A condition that
   the repository cannot show is asked to the user; without an answer the phase does not change. The removal is a branch
   of its own, and names its migration in `removes`; for what is not in a database the log of the plan says
   which release removed it.
8. Run the check, and read the plan again: valid YAML, no example left, every rule held or named in the reply. The reply
   opens with what is still there, until when, and who removes it.

Whether a change of an API or of a message breaks its clients is told by the checks of `api-design`; here is when the
old form goes. Showing a new version to a part of the users is the release's business.

## 3. Review

Read the tailoring at the path section 1 gives, and never create it here. Take the branch, against its merge base with
the default branch; a plan or the whole project when the user says so. Run the check, with the project's copy or this
skill's with `--root`, and keep its output and exit status.

Hand the review to the `project-reviewer` agent with: the absolute path of this skill's folder, the repository root, the
commit and the date, the scope (the base of the branch and the output of its diff, since the agent has no shell, or the
paths), the tailoring's path or "none", the folder of the plans, the decisions folder if any, the check's output. Do not
add your own assessment. Give its report as it is, table and closing block included; your own remarks, if any, go after
it, below a horizontal line. A review writes nothing in the project.

## 4. Survey

With the tailoring found as in section 3, and the whole project unless the user names paths, fill the report of
[references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. The report is the
reply, and nothing is written in the project. A defect met on the way goes in no section: add, below a horizontal line,
one sentence that says where there is something to look at, and offers a review.

## Example

A library's price field `cost` becomes `price`, in its HTTP answer and in the table. The plan is `phased`: the shop's
till reads `cost` and is updated when its supplier comes, twice a year. First phase: the table gets `price`, both are
written, the answer carries both; going back is releasing the version before, which the catalogue team tries on the test
system before the release. `condition`: the access log has no answer to a till older than 4.2 for 30 days. `remove_by:
2031-02-11`, `owner: catalogue team`, both in `proposed`. The migration that drops `cost` is in the plan as text; the
check would refuse it in this branch.
