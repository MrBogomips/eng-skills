---
checks:
  - id: flags
    run: "python3 .ops-skills/scripts/rollout.py flags"
    rules: [OPS-L5, OPS-L6]
  - id: release
    run: "python3 .ops-skills/scripts/rollout.py release"
    rules: [OPS-L1, OPS-L2, OPS-L3]
---

# Executable checks

Both checks are subcommands of `rollout.py`, which the skill copies into the project. They read the tailoring file,
`.ops-skills/release-rollout.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI, add
`python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of the
reviewer's report, `source: check`. A `notice:` line names something not verified, even when the check passed.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the exit
status, though the verdict counts it. When its entry names an accepted decision, `waived_by` carries it and the verdict
leaves it out. An expired flag and a way back not tried come with time: only a decision covers them. `--today
YYYY-MM-DD` counts from another date.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there: plugin, version, skill, script, start, duration and outcome, and nothing from the project.

## `flags`

Finds, in any language whose files have a usual suffix:

- a flag the code reads and the register does not hold;
- a flag of the register that nothing reads;
- a temporary flag past its date, or a flag without the owner, the date or a known kind.

It looks for the functions of `calls` and takes their first argument: a text, or a constant whose definitions all give
the same text. Any other argument is a notice, with its place: read it by hand. While there is one, a flag that nothing
seems to read is a notice too.

Does not see: a flag read by a function that is not in `calls`, or read whole from its file; a name that is not the first
argument; a call after code on a line that a comment takes away, or inside a comment that begins on an earlier line. It
does not say what value a flag has, nor whether it is right. Folders of tests and of build output are left out.

Not run when the register or a folder is missing, `calls` is empty, or no such call exists in the code.

## `release`

Finds a strategy that is missing or is not one of the four; steps, person or signals missing from a release in steps; a
signal with no number, no time, or a usual value that already passes the number; a way back whose script does not exist,
that does not say how long it takes or why the data allows it, never tried, or tried too long ago.

It compares what the tailoring declares; it does not judge whether the scripts do it, or the evidence shows it. That is
the reviewer's part.

## In CI

Both take seconds and need no build.

`flags` depends on the code: add it to the checks of a change. An expired date also makes it fail, on a change that has
nothing to do with it: that is how the owner hears. When the project wants no such stop, run it on changes with a
date in the past, `--today 2000-01-01`, and once a week as it is.

`release` depends on the date and on a trial only a person can make: run it on a schedule, once a week, where a failure
reaches who releases, and never as a check that blocks merges.

When the project has no CI, do not choose one for it: give the commands in the reply, as checks nobody runs yet, and
propose who runs them and when.

Which changes run a job and which jobs block a merge are the pipeline's design (EFF-1). When the project has
`.ops-skills/delivery.md`, declare the job of `flags` there, among its `gates`.
