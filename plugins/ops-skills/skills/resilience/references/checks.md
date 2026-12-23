---
checks:
  - id: dependencies
    run: "python3 .ops-skills/scripts/resilience.py dependencies"
    rules: [OPS-R1, OPS-R2, OPS-R3]
  - id: data
    run: "python3 .ops-skills/scripts/resilience.py data"
    rules: [OPS-R7, OPS-R8, OPS-R9, OPS-R10]
---

# Executable checks

Both checks are subcommands of `resilience.py`, which the skill copies into the project. They read the tailoring file,
`.ops-skills/resilience.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI, add
`python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of
the reviewer's report, `source: check`. A `notice:` line names an entry left `open` or something the check did not
read: that part is not verified, even when the check passed.

Both compare what the tailoring declares; they do not judge whether the code or the script does it. That is the
reviewer's part.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the
exit status. When its entry names an accepted decision, `waived_by` carries it. The list only gets shorter: a notice
names the entries that match nothing any more.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there, with the check's outcome and duration only.

## What each check sees

| Check | Finds | Does not see | Not run when |
|---|---|---|---|
| `dependencies` | In C# and Java, a file with a client of a known kind (HTTP, database, broker, mail, storage, cache) that no entry of that kind covers; an entry with no time limit, with retries that do not say how many, how spaced, what makes them harmless and what comes after, with no effect for users or no test; a file it names that does not exist. | A second service called from a file already covered; a client of a library it does not know, or wrapped by the project's own; whether the time limit is applied. | No client is recognised in a C# or Java service, a folder is missing, or there are no `services` or `dependencies`. |
| `data` | Copies rarer than the loss accepted, with no place away, no alert, or made by a file that does not exist; a copy never restored, restored too long ago, too slowly or with too much lost; data with no end, or that nothing deletes; copies kept longer than the data. | Data no entry names; whether a copy is complete or was really made; whether the evidence of a restore is true. | There is no `data` or `restore_every_days`, or an entry of `restores` is incomplete or in the future. |

## In CI

Both take seconds and need no build. `dependencies` depends on the services' code and on the files the tailoring names:
add it to the checks of a change.

`data` also depends on the date: it turns red by itself when the last restore gets old, which is its purpose. Run it on
a schedule, once a week, where a failure reaches the people who restore, and not as a check that blocks merges.

Which changes run a job, where the full run stays and which jobs block a merge are the pipeline's design (EFF-1). When
the project has `.ops-skills/delivery.md`, declare the new job there, among its `gates`. Otherwise add it as a plain
job that runs on every change, with no path filter: a blocking check that a filter skips blocks nothing.
