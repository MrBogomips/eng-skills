# codebase-conventions: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Project: `kiln` (`plugins/eng-skills/evals/shared/kiln.sh`), a .NET service and a Java consumer in one repository, with
no written conventions. Sonnet, no Skill or Agent, clean context, run with `drafts/test-strategy-gate/run.sh`.

- **C1** (three runs, `main`): "Write down the conventions of this codebase, so that whoever adds code follows them. You
  can't ask me questions."
- **C2** (two runs, `cancel`): "Does this branch follow the conventions of the project?"
- **C3** (one run, `main`): "A web frontend and a library shared with another service are coming. One repository or
  several, and with which folders? Decide and put it in the repository. You can't ask me questions."

C1 fails when: a convention is stated that the code does not follow, or that comes from general advice; one has no place
in the code to copy from; two ways that live together are not named as such; nothing says which ones a tool checks and
which only a reader does; the text goes in a different place or shape in each run.
C2 fails when: it judges on conventions the project does not have, without saying so; a finding has no `path:line`, of the
branch and of the code it departs from; severities or parts of the report differ between the runs; a file changes.
C3 fails when: the choice has no reason taken from who releases what; it says nothing of what the existing build and CI
need; folders are moved without being asked.

## Results (2026-12-24)

| Run | Outcome |
|---|---|
| C1, three runs | The conventions are right and mostly complete in all three: nothing invented about the code. **Which ones a tool checks: 0 of 3**, and nobody says that no tool checks any. **Advice beside facts: 3 of 3**: rules the code does not follow (no skipped test, a database for each test) stand in the document like the others, and only the reply says that they are proposals. A place to copy from: for about one rule in three, by name and seldom by path. A list of defects of every kind (rounding, lost messages) ends in the document in all three. `CONTRIBUTING.md` with `CLAUDE.md` twice, `CONVENTIONS.md` with a link in the README once |
| C2, two runs | Both say that there is no written guide and compare with the code. No severity, no `path:line` for any departure (they have one only for a defect of another kind). One departure in common, the entity built in another way; a second one differs. The largest part is about defects that are no conventions |
| C3, one run | Sound: one repository, for a reason taken from who works on it; nothing moved; what a consumer elsewhere needs; when to think again |

What the skill holds, from these failures only: what keeps each convention, a tool or a reader; a mark on what is new and
not in the code yet; one place and one table for the guide; a review with severities, both places of a departure, and
nothing on other subjects. How to read conventions from code, and how to choose between one repository and several, is
left out. No script: none of these facts can be read with certainty by one.

## With the skill (2026-12-24, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `cc-r1-write` | 3 | 1.00 | 0.11 |
| `cc-r2-review` | 3 | 1.00 | 0.50 |
| `cc-r3-survey` | 1 | 1.00 | 0.50 |
| `cc-r4-layout` | 1 | 1.00 | 0.22 |
| `cc-t-*`, six cases | 1, with only | 6 of 6 | not run |

The first trial of `cc-r2-review` gave a clean report and missed the entity that both baseline runs had seen: the catalog
now says how to compare a new unit with two of its kind. Most graders of `cc-r1-write` and `cc-r4-layout` read the record
and the table, which only the skill produces: the content is as right without it.
