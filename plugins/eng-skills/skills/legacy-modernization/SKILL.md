---
name: legacy-modernization
description: "Changes existing code that has no tests or no clear boundaries, in steps that can be checked: what it does today is fixed by tests that stay, then the structure moves, then the behavior changes, each on its own. Use when code nobody dares to touch is to be cleaned up, split, moved or replaced, when a service needs a plan to be modernized, or to review a branch that only moves code. Adds a tailoring file, `.eng-skills/legacy-modernization.md`. Not for finding design problems (clean-architecture, ddd-architect), choosing tests (test-strategy) or schema changes (safe-migration)."
metadata:
  minimum-model: Sonnet class or above
---

# Legacy modernization

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already find the odd rules in old code and split it well. What goes wrong is the order: the move and the new
behavior land as one change, so nobody can check one without the other; the comparison with the old code is made once,
by a program that is thrown away; and a plan has steps that never end. This skill fixes the steps.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): follow them in a change and
in a plan, cite them in a review, and never change a severity. Paths to the skill's own files are relative to this
skill's folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill legacy-modernization`. If it prints
a time, call the same script before the final reply, for whatever reason: `end --skill legacy-modernization --started
<that time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed`
when an error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Clean up, split, move or replace a piece of code | `change` | sections 1 and 2 |
| Where to start, a plan for a service or a module | `plan` | sections 1 and 3 |
| Review a branch that moves or replaces old code | `review` | section 4 |

## 1. Tailoring

Read `.eng-skills/legacy-modernization.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are
the keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/tailoring.md](assets/tailoring.md), whose values are all examples, and tell the user. When nobody can answer a
question, choose, name the key in `proposed`, and say so.

A question, such as whether a module is worth the work, is answered first, from the code and its history; the plan is
then offered, not written.

The tailoring never waives a rule. A waiver is an accepted decision whose `realizes` names the rule and whose text
allows what the rule forbids.

## 2. Change

Three steps, in this order. Each leaves the project working and is a commit of its own, on a branch that is not the
default one: the request for such a change is the request for these commits, unless the user or the project says not to
commit. Then give each step as a patch file in the folder the user names or, without one, outside the repository.
Never push.

1. **Pin.** Write tests of what the touched part does today and run them on the code as it is, before you change it.
   - Take hold of the code where it will not move: the endpoint, the public method, the message. A test on a class that
     does not exist yet cannot run on the old code. A small change that only opens such a place (a parameter, a visible
     method) may come first, in the same commit, and changes no result.
   - The expected values are what the old code gives, on both sides of each limit in it, also where that looks wrong.
     A result that looks like a mistake has a test whose name says so, and a line in the reply: it is a question for
     whoever owns the rule, not something to correct.
   - Tests that cannot run here are written all the same; the commit message and the reply say `not run on the old
     code`, and that the next steps wait for them. Give the command.
2. **Move.** Change the structure and nothing else. The tests of step 1 pass without a change to what they expect. When
   you compared old and new on more inputs, keep that as a test or say that it is gone.
3. **Change.** The new behavior, with the tests that say so: here, and only here, an expected value changes. The
   commit message says what is different for users, with one example before and after.

A request with no new behavior stops at step 2. One with only new behavior has no step 2: do not add one.

When the old code stays in use beside the new one, a copy, a flag or two paths, write the end in `coexisting`: the
condition, the owner and the date. When others outside the change use the old form, such as a table, an endpoint or a
message, its end is a plan of `safe-migration`.

The reply opens with what changes for users, then the three commits, then the questions. Defects outside the touched
part are one line each, not corrected.

## 3. Plan

1. Measure before you order: how often each part changed and with which corrections (`git log --format= --name-only`),
   what depends on it, what a mistake there costs, what tests it has. A history too short to tell is said so.
2. Write the plan from [assets/plan.md](assets/plan.md), at `plan`. The parts that change often and cost most come
   first; what is ugly and never changes stays as it is, on the list of what is left alone.
3. Each step is pin, move or change, never two of them. It has an end that somebody can check: a command, a query, a
   figure. No behavior is changed, defects included, before the part it is in is pinned; when damage happening now
   cannot wait, the step says so and pins at least what it touches.
4. The plan says when the whole work stops. A percentage of coverage or "clean code" is no such point.
5. Defects you found are a list with their place, each tied to a step or left to the user. What tests to write in
   general is in the record of `test-strategy`, the target structure in those of `clean-architecture` and
   `ddd-architect`: link to them when they exist, and do not design it again here.

## 4. Review

Read the tailoring at the path section 1 gives, and never create it here. Take the branch, against its merge base with
the default branch, or the plan when the user asks about the plan.

Hand the review to the `project-reviewer` agent with: the absolute path of this skill's folder, the repository root, the
commit and the date, the scope (the base of the branch, the list of its commits with their messages and files, and the
output of its diff, removed lines included, since the agent has no shell), the tailoring's path or "none", the decisions
folder if any. Do not add your own assessment. Give its report as it is, table and closing block included; your own
remarks, if any, go after it, below a horizontal line. A review writes nothing in the project.

## Example

A page of a library's site computes the fine for a late book among the lines that draw it, and the fine is to stop at
five euro. *Pin*: tests ask the page for a book one day late, thirty days late and never returned, and expect what it
shows today, also that a book returned on a Sunday costs one day more: the test is called
`sunday_counts_twice_is_this_intended`. *Move*: the lines become `Fine.of(days, returned)`; no expected value changes.
*Change*: the limit of five euro, two tests with new values, and "a book thirty days late was 6.00, now 5.00". The reply
asks about Sundays. The page also builds its query from text: one line in the reply.
