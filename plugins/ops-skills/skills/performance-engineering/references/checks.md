---
checks:
  - id: objectives
    run: "python3 .ops-skills/scripts/performance.py objectives"
    rules: [OPS-P2]
  - id: limits
    run: "python3 .ops-skills/scripts/performance.py limits <samples>"
    rules: [OPS-P6]
  - id: compare
    run: "python3 .ops-skills/scripts/performance.py compare <before> <after>"
    rules: [OPS-P6]
---

# Measurements and executable checks

They are subcommands of `performance.py`, which the skill copies into the project. They read the tailoring file,
`.ops-skills/performance-engineering.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In
CI, add `python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing:
without PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of the
reviewer's report, `source: check`. A `notice:` line gives a result, or names something not verified, even when the
check passed.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the exit
status, though the verdict counts it. When its entry names an accepted decision, `waived_by` carries it and the verdict
leaves it out; the script does not open the decision. A finding of `limits` or `compare` needs that decision: without
it, the entry would hide every later slowdown.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there: plugin, version, skill, script, start, duration and outcome, and nothing from the project.

## `measure <file>`

Not a check: it puts load on `base_url` and writes the times to a new file of samples. For each objective with `paths`
it makes five runs (`--runs N` for another number, `--only NAME` for one objective, repeated for more). A run sends
`at_once` GET requests together, waits for all of them, and does so `rounds` times, after one round that is not counted.
The notices say what was sent.

One file holds one version. A file that is there already is refused, unless `--add` says that these are more runs of the
same version; `limits` judges everything it finds in the file.

It refuses an address that is not this machine, unless `hosts` names it. It cannot tell a local address that leads to
another machine, such as a tunnel, nor which database the application uses. It stops, with nothing added for that run,
when an answer is an error or a redirect, breaks off, takes more than two minutes, or is smaller than `at_least_bytes`.
After an error the message comes at once, and the program ends when the other requests of that round do; an answer whose
headers trickle in has no time limit. It sends no header of yours, so an address that needs a sign-in is measured with
another tool, and opens a new connection for each request. A program that compiles while it runs may need more than one
round to warm up: measure once into a file you throw away.

To compare two versions that can run side by side, measure them in turn, one run each time, so that what else the
machine does falls on both. Start with no `before.csv` and no `after.csv`: `--add` would mix today with another day. The
front matter is the same, with the other `base_url` in a second file:

```sh
for i in 1 2 3 4 5; do
  python3 .ops-skills/scripts/performance.py measure before.csv --add --runs 1 --tailoring <file with the old address>
  python3 .ops-skills/scripts/performance.py measure after.csv --add --runs 1
done
```

## The file of samples

CSV with the columns `name,run,ms`, one line for each request. Any tool can write it. `name` is the objective, `run` a
whole number: samples taken at another time, or after a restart, are another run. The total of one execution, or of one
night, is a run of one sample.

## `objectives`

Finds an objective that lacks what it is, its percentile, its limit, its load or its environment, one that has `paths`
and no `at_once` or `rounds`, and a project with no objective. Does not see whether the load is the real one, nor
whether something people wait for is missing.

## `limits <samples>`

Finds an objective whose limit is passed. For each run it takes the percentile of the objective, and compares the median
of the runs with the limit. A run over the limit is a notice when the median is under it, and so is a run too short for
its percentile: twenty requests are the least for the 95th.

It passes only when it judged every objective, and an objective takes five runs. Otherwise the check is not run and
names the ones left out; `--only NAME` judges the others alone.

## `compare <before> <after>`

Finds an objective that got slower. For each run it takes the percentile, the median for a name that is no objective,
then asks how often runs of one and the same version would differ this much by their order alone (Mann-Whitney, exact
when no two runs are equal). Under 1 time in 100 the difference is shown. Otherwise the notice says that no difference
is shown, which is not the same as no difference: five runs show only one so large that the two sides do not overlap.
More runs, or a quieter machine, show smaller ones. A slowdown of the median from 0 to 5% is a notice and does not fail;
when the runs are slower by their order and their median is lower, the check fails, because the times fall in separate
groups.

It takes 5 to 60 runs on each side; other objectives are named and not compared. It shows a difference, not its cause:
two sides measured on different days, machines or data differ for reasons that are not the version.

## When to run them

`objectives` depends on the tailoring alone and takes no time: add it to the checks of a change that touches it.
`measure`, `limits` and `compare` need the system running with its data on a quiet machine: run them before a release,
not on every change, and not on a shared CI runner, whose noise hides what they look for. When the project has no CI, do
not choose one: give the commands in the reply, and propose who runs them and when.
