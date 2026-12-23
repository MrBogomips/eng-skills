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
reported as such, and in CI it fails the job: it is never read as passed. A wrong argument also exits 2, with its
message on standard error. The output ends with the findings block of
the reviewer's report, `source: check`. A `notice:` line names something not verified, even when the check
passed: an entry left `open`, a figure only proposed, an exemption and its reason, something outside the repository,
code that was not read. It also names entries of `known` to correct.

Both compare what the tailoring declares; they do not judge whether the code or the script does it. That is the
reviewer's part.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the
exit status, though the verdict counts it. When its entry names an accepted decision, `waived_by` carries it and the
verdict leaves it out. After the first run the list only gets shorter: a notice names the entries that match nothing any
more. What comes with time (no restore, a restore too old, an open entry past its date) is covered only by a decision.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there: plugin, version, skill, script, start, duration and outcome, and nothing from the project.

Neither check runs without PyYAML, or when the tailoring file is missing, cannot be read, gives a key twice, cuts an
unquoted text at its comma, or has entries without a name or with the same one. `--today YYYY-MM-DD` counts from
another date.

## `dependencies`

Finds:

- in C# and Java, a file with a client of a known kind (HTTP, database, broker, mail, storage, cache) that the `code`
  of no entry of that kind covers;
- an entry with no time limit, or with no file that sets it;
- retries that do not say how many, how spaced, what makes them harmless and what comes after;
- an entry with no effect for users or no test, or that names a file that does not exist;
- an open entry with no date, or past it.

Does not see:

- a second service called from a file an entry already covers;
- a client of a library it does not know, or wrapped by the project's own;
- build output and test code: folders named `test` or `tests`, or whose name ends like a test project's (`Gate.Tests`,
  `GateTests`). A C# folder such as `BloodTests`, with a client and no project file in it, is named in a notice: when it
  runs in production, list it in the service's `also`;
- whether the time limit is applied. A type of the project with the name of a client, such as an enumeration called
  `DataSource`, counts as one.

Not run when no client is recognised in a C# or Java service and nothing new was found besides what `known` lists, when a folder is missing, or
when `services`, `dependencies`, a `kind` or a `stack` is missing or not one of the values.

## `data`

Finds:

- copies rarer than the loss accepted, with no place away, no alert, or made by a file that does not exist;
- a copy never restored, restored too long ago, too slowly or with too much lost, and no written steps;
- data with no end, that nothing deletes, or whose deletion is not switched on;
- copies kept longer than the data, also when the data is inside the copy of another entry;
- an open entry with no date, or past it. The values the entry does give are still compared.

Does not see:

- data no entry names;
- whether a copy is complete or was really made;
- whether the evidence of a restore is true.

An entry of `restores` that is incomplete, in the future or without its evidence is not counted, and a notice says so.
Not run when there is no `data`, or `copy.with` names an entry that has no copy of its own.

## In CI

Both take seconds and need no build. `dependencies` depends on the services' code and on the files the tailoring names:
add it to the checks of a change.

`data` also depends on the date: it is red until the first real restore, and turns red again when the last one gets old,
which is its purpose. Run it on a schedule, once a week, where a failure reaches the people who restore, and never as a
check that blocks merges.

When the project has no CI, do not choose one for it: run `data` once a week from the scheduler that starts the copies,
with a failure sent to the same people, and give the command of `dependencies` in the reply, as a check nobody runs yet.

Which changes run a job, where the full run stays and which jobs block a merge are the pipeline's design (EFF-1). When
the project has `.ops-skills/delivery.md`, declare the job of `dependencies` there, among its `gates`. Otherwise add it
as a plain job that runs on every change, with no path filter: a blocking check that a filter skips blocks nothing.
