---
checks:
  - id: planned-removals
    run: "python3 .eng-skills/safe-migration/change_plans.py"
    rules: [MIG-P3, MIG-P6]
---

# Executable checks

Copy [`scripts/change_plans.py`](../scripts/change_plans.py) to the folder `safe-migration/` beside the tailoring file,
by default `.eng-skills/safe-migration/change_plans.py`. It needs Python 3.9 or later and `git`, and nothing else.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such and is never read as passed. The output ends with the findings block of the reviewer's report,
`source: check`.

Fails on:

- a migration, added or edited since the commit the branch started from, that drops, renames or retypes a table or a
  column, or empties a table, and that no plan names in `removes` (MIG-P6);
- one named by a plan in phases that is new in the same branch, or that is not at `phase: remove` (MIG-P6): the plan
  comes with the first phase, the removal with a later one;
- an open plan with no `owner`, `condition` or `remove_by`, and a plan in one step with no `why` (MIG-P3).

Did not run (`2`) when a migration is of a kind it does not read (Java, XML, YAML, another library in C#), in another
encoding than UTF-8, or holds SQL it is not sure to understand: a placeholder in it, a `DO` block written as a quoted
text, or SQL run from a text (`EXECUTE`, `EXEC`, `PREPARE`) in a file where any text has the word `drop`, `alter`,
`rename` or `truncate`, also when that text removes nothing: the file is listed as `NOT READ`. Name it in the `removes`
of its plan or, once somebody saw that it removes nothing, in the tailoring: `read_by_hand: [V5__copy.java]`.

Lists every removal that a plan names, for the reviewer to compare with the plan: the name covers the whole file. Lists
every plan, with `OVERDUE` on those past their date. A date that passes fails nothing: it must not stop work that
has nothing to do with it. To be told, run it on a schedule too and look for that word.

Reads SQL files and the `Up` method of EF Core migrations, the SQL in its texts included. Does not see:

- what was merged before and is not released yet: two branches of the same release pass one by one;
- a column that becomes required, a constraint, data deleted by a `delete`: the review reads those;
- views, what a function removes when it is called, a text kept in a variable between `$$` and run later, a word cut
  between two texts;
- in EF Core, a text prepared in one `Sql()` call and run in another: each call is read alone;
- a block with a comment between `DO` or `EXECUTE IMMEDIATE` and its text;
- undo files (`U2__….sql`, `….down.sql` beside its `….up.sql`) and what follows a `-- migrate:down` line, which are the
  way back;
- operations, messages and functions: `api-design` has checks for the first two.

It takes for a removal, and asks a plan in one step for, the drop of a table made in the same branch, a `MODIFY` or an
`ALTER COLUMN` that writes the same type again, and an `AlterColumn` of EF Core that does not write both types.

## In CI

    python3 .eng-skills/safe-migration/change_plans.py --base "$BASE"

It needs the full history (`fetch-depth: 0`) and a commit to compare with: on pull requests
`BASE: origin/${{ github.base_ref }}`, on pushes to the integration branch `BASE: ${{ github.event.before }}`. An `if:`
leaves it out of the runs that have no commit before. When the project has no CI, do not choose one for it.
