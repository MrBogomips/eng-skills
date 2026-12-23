---
checks:
  - id: planned-removals
    run: "python3 .eng-skills/safe-migration/change_plans.py"
    rules: [MIG-P1, MIG-P3]
---

# Executable checks

Copy [`scripts/change_plans.py`](../scripts/change_plans.py) to the folder `safe-migration/` beside the tailoring file,
by default `.eng-skills/safe-migration/change_plans.py`. It needs Python 3.9 or later and `git`, and nothing else.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such and is never read as passed. The output ends with the findings block of the reviewer's report,
`source: check`.

Fails on:

- a migration, added or edited since the commit the branch started from, that drops, renames or retypes a table or a
  column, or empties a table, and that no plan names in `removes` (MIG-P1);
- one named by a plan in phases that is new in the same branch (MIG-P1): the plan comes with the first phase, the removal
  with a later one;
- an open plan with no `owner`, `condition` or `remove_by`, and a plan in one step with no `why` (MIG-P3).

Lists every plan, with `OVERDUE` on those past their date. A date that passes fails nothing: it must not stop work that
has nothing to do with it. To be told, run it on a schedule too and look for that word.

Reads SQL files and the `Up` method of EF Core migrations, the SQL in its texts included. Does not see:

- other kinds of migrations (Java, XML, YAML): they are listed as `NOT READ`, and the pull request says what they do;
- what was merged before and is not released yet: two branches of the same release pass one by one;
- a column that becomes required, a constraint, data deleted by a `delete`: the review reads those;
- undo files (`U2__….sql`, `….down.sql`), which are the way back;
- operations, messages and functions: `api-design` has checks for the first two.

It takes for a removal, and asks a plan in one step for, the drop of a table made in the same branch, and an
`AlterColumn` of EF Core that does not write both types.

## In CI

    python3 .eng-skills/safe-migration/change_plans.py --base "$BASE"

It needs the full history (`fetch-depth: 0`) and a commit to compare with: on pull requests
`BASE: origin/${{ github.base_ref }}`, on pushes to the integration branch `BASE: ${{ github.event.before }}`. An `if:`
leaves it out of the runs that have no commit before. When the project has no CI, do not choose one for it.
