---
name: test-strategy
description: "Decides how a project tests and keeps the choice on record: levels, what a unit is, what stays real and what is replaced by a double, isolation, test data, skipped tests. Use when setting or changing a testing strategy, when writing the tests of a change, when the tests of a branch or of a project are to be reviewed, or when asked which tests exist and what they mock. Adds a tailoring file, `.eng-skills/test-strategy.md`, and a check on skipped tests. Not for fixing one failing test, measuring coverage, architecture tests (ddd-architect, clean-architecture), or tests of the user interface."
metadata:
  minimum-model: Sonnet class or above
---

# Test strategy

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already know how to write good tests. What goes missing is the choice behind them: each session decides again what
is real and what is replaced, in a new document or in none, and each review has a new shape. This skill fixes where the
choices are kept and the shape of what comes out.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them in a review, never
in a survey, and never change a severity. Paths to the skill's own files are relative to this skill's folder; every
other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill test-strategy`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill test-strategy --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error
stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review tests | `review` | section 4 |
| Describe the tests that are there | `survey` | section 5 |
| Decide or change how the project tests | `setup` | sections 1 and 2 |
| Write the tests of a change | `tests` | sections 1 and 3 |

## 1. Tailoring

Read `.eng-skills/test-strategy.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the keys
of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/tailoring.md](assets/tailoring.md): keep its comments and replace every value, which is an example. Tell the
user.

A value records what the project does once your change is in, not what it ought to do. Take the choices already made from
the project's documents, its accepted decisions and its tests. A choice only a person can make, and that nobody made, is
proposed: name its key in `proposed` and say so in the reply.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose `realizes`
names the rule.

## 2. Set the strategy

1. Read the tests that are there, and what the code leaves to the database, the broker or the clock to decide. Settle
   every key of the template, `unit`, `property_tests` and `mutation_tests` included: `none` is a choice too, with its
   reason in the notes.
2. Bring the existing tests in line with the choices when that is small; otherwise list what is left, in the reply.
   Every skipped test is enabled, deleted, or given a reason and a date. A date you choose is a proposal: say which.
   A test you delete is named in the reply, with what it was waiting for.
3. Keep the prose for people in one document, `guide`: for each kind of change, which test to write and which test to
   copy. It names the tailoring for the choices and does not repeat them. Use the document the project has. One line in
   `AGENTS.md` (or `CLAUDE.md`) sends whoever adds behavior to the guide, and to this skill when it is installed.
4. Add the check on skipped tests, as [references/checks.md](references/checks.md) says, and run it with the tests.
5. A defect of the product you meet on the way is reported, not fixed, unless the user asks.

Offer the choices that are hard to take back to the project's decision register, through the `adr` skill when it is
installed. Without a register they stay in the tailoring.

## 3. Write the tests of a change

1. With no tailoring, do not stop to design a strategy: write the file with the keys this change settles (what is real,
   what is replaced, isolation, test data), leave the others out, and offer a `setup` in the reply.
2. Follow the choices on record. When the change needs one that is not there, or a different one, change the tailoring
   in the same change and say so.
3. Compare the code with what the project's documents promise. A test that fails because the code is wrong stays, red,
   and the reply says so first: never bend it to the code.
4. Break the code on purpose in a copy outside the project, and see a test fail for each rule of the change.
5. Reply with: the defects found, the outcome of the tests (`passed`, `failed`, `not run` and why), the choices added to
   the tailoring, what is not tested.

Containers and copies you started for the work are stopped and removed at the end.

## 4. Review

Run this skill's copy of the check, `python3 "${CLAUDE_SKILL_DIR}/scripts/skipped_tests.py"`, never the project's, which
the change under review can alter. Then hand the review to the `test-reviewer` agent with: the repository root, the
commit and the date, the scope (paths, or the base of the branch), the tailoring's path, the guide or any other document
that says how the project tests, the decisions folder if any, the output of the check, and the absolute path of this
skill's folder. Do not add your own assessment. A review writes nothing in the project: with no tailoring, the reviewer
takes the choices from the project's documents and tests.

Give its report as it is, table and closing block included. Your own remarks, if any, go after it, below a horizontal
line.

## 5. Survey

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/skipped_tests.py" --count` for the counts, then fill the report of
[references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. The report is the
reply. A defect met on the way goes in no section: add, below a horizontal line, one sentence that says there is
something to look at, where, and offers a review.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A seed library asks for the tests of a new rule: a packet can be borrowed again only thirty days after its return. No
tailoring exists. The rule gets a direct test at twenty-nine, thirty and thirty-one days; the query that lists the
packets gets one on the project's MySQL. The test at thirty days fails, because the code counts thirty-one: it stays
red, and the reply opens with it. The new `.eng-skills/test-strategy.md` holds four keys: MySQL real, the label printer
replaced, own data for each test, builders. The reply offers to settle the rest.
