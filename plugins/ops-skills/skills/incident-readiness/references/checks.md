---
checks:
  - id: runbooks
    run: "python3 .ops-skills/scripts/incidents.py runbooks"
    rules: [OPS-I1]
  - id: actions
    run: "python3 .ops-skills/scripts/incidents.py actions"
    rules: [OPS-I3]
  - id: due
    run: "python3 .ops-skills/scripts/incidents.py due"
    rules: [OPS-I2, OPS-I3, OPS-I4]
---

# Executable checks

The checks are subcommands of `incidents.py`, which the skill copies into the project. They read the tailoring file,
`.ops-skills/incident-readiness.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI,
add `python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of the
reviewer's report, `source: check`. A `notice:` line names something not verified, even when the check passed.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the exit
status, though the verdict counts it. When its entry names an accepted decision, `waived_by` carries it and the verdict
leaves it out; the script does not open the decision. Every finding of `due` or of a `high` rule is covered only with a
decision. `--today YYYY-MM-DD` counts from another date.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there: plugin, version, skill, script, start, duration and outcome, and nothing from the project.

## `runbooks`

Finds an alarm that wakes a person and names no runbook, or a file that does not exist.

Reads alert rules in the format of Prometheus, in YAML files, the `PrometheusRule` resource included. An alarm of
another product is read from `alarms.others`, kept by hand. A runbook at a web address, or outside the project, is a
notice: nobody checked that it is there. A path that begins with `/` starts at the project's root. So is a part of a
file that is not read: another kind of document, labels given to a whole group, a waking label written by a template.

Does not see: what a runbook says, nor whether its commands exist; an alarm in no file of the tailoring, or added to the
other product and not to `others`; which receiver an alarm goes to, since `wakes` names a label and not a route: one
that wakes someone through the default route goes in `others`.

Not run when a file is missing, is not YAML, such as a template, or holds no alert rule.

## `actions`

Finds an action with no owner or no date, in the tables of the Markdown files of `actions.files` whose header has the
columns of the owner and of the date. A cell that is empty, or that holds only marks, `tbd`, `todo`, `none`, `n/a` or
`unassigned`, is no owner; any other word is one. A date is written YYYY-MM-DD, and the last one of the cell counts. A
closed action needs no date.

A file with no such table is a notice, since its actions, if any, were not read. A cell marked `(proposed)` passes, with
a notice.

Reads only rows that begin with `|`. Does not see: another table of the same file with other titles; whether an action
says how to tell that it worked. A table in a block of code counts as real, and a `|` inside a cell needs a backslash.

Not run when the folder is missing or holds no Markdown file, or when a state in `actions.closed` has no letters. The
last one stops `due` too.

## `due`

Finds what time has made late:

- a runbook of an alarm that wakes a person, with no date of a trial, or one older than `runbooks.try_every_days`;
- a way of paging never tried, or tried longer ago than `paging.try_every_days`, when an alarm wakes a person;
- an action whose date has passed and whose state is not one of `closed`, whatever marks or figures stand beside it. Any
  other word there, such as a name or a month, leaves the action open: write it in another column.

A folder of analyses that does not exist yet is a notice here, as long as an alarm wakes a person.

The date of a trial comes right after the text of `runbooks.tried`: after any other word, such as `never`, it does not
count, and neither does one in the future. A runbook that is not a file of the project is a notice. The script does not
know whether a trial took place, nor which of the people on call the test page reached.

## When to run them

They take seconds and need no build. A check whose input does not exist yet, such as `actions` before the first
analysis, is left out until it does. `runbooks` and `actions` depend on the files alone: add them to the checks of a
change. `due` depends on the date and on what only a person can do: run it on a schedule, once a week, where a failure
opens a ticket or sends a message in working hours. It never pages anyone and never blocks merges. When the project has
no CI, do not choose one: give the commands in the reply, and propose who runs them and when.
