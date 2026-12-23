---
checks:
  - id: flags
    run: "python3 .ops-skills/scripts/rollout.py flags"
    rules: [OPS-L5, OPS-L6]
  - id: expired
    run: "python3 .ops-skills/scripts/rollout.py expired"
    rules: [OPS-L5]
  - id: release
    run: "python3 .ops-skills/scripts/rollout.py release"
    rules: [OPS-L1, OPS-L2, OPS-L3]
---

# Executable checks

The checks are subcommands of `rollout.py`, which the skill copies into the project. They read the tailoring file,
`.ops-skills/release-rollout.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI, add
`python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of the
reviewer's report, `source: check`. A `notice:` line names something not verified, even when the check passed.

A finding listed in `known`, with the name printed in square brackets, is still printed and does not count for the exit
status, though the verdict counts it. When its entry names an accepted decision, `waived_by` carries it and the verdict
leaves it out; the script does not open the decision. An expired flag, and every finding of a `high` rule, are covered
only with a decision. `--today YYYY-MM-DD` counts from another date.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there: plugin, version, skill, script, start, duration and outcome, and nothing from the project.

## `flags`

Finds, in C#, Java, Kotlin, Scala, Groovy, JavaScript, TypeScript, Vue, Svelte, Python, Ruby, PHP, Go, Rust, Swift and
Dart files:

- a flag the code reads and the register does not hold;
- a flag of the register that nothing reads;
- a flag without an owner or a known kind, or a temporary one without a date.

It looks for the functions of `calls` and takes their first argument: a text, or a constant whose name begins with a
capital and whose definitions given as a text all agree. Any other argument is a notice, with its place: read it by
hand. While there is one, a flag that nothing seems to read is a notice too.

Does not see: a flag read by a function that is not in `calls`, or read whole from its file; a name that is not the
first argument; a call with no parentheses, or on a line that begins with a comment. It counts as a read a call in a
comment that follows code or begins on an earlier line. A definition written `isOn(name) {`, with no keyword and no
type, counts as a call that cannot be told. A property with the name of a constant is taken for it. It does not say what
value a flag has, nor whether it is right. Test files, and folders named for tests or build output (`build`, `out`,
`target`, `dist`, `bin`, `obj`), are left out.

Not run when the register or a folder is missing, `calls` is empty, or no such call exists in the code. In the last
case, an empty register passes with a notice, and when the register alone has a finding, the check fails instead and a
notice says that the code was not compared.

## `expired`

Finds the temporary flags past their date, and names the owner. It reads the register only.

## `release`

Finds a strategy that is missing or is not one of the four; steps, person or signals missing from a release in steps; a
signal with no number, no time, or a usual value that already passes the number; a way back whose script does not exist,
that does not say why the data allows it, never tried, or tried too long ago. Not run when the tailoring says nothing
about releases yet.

It compares what the tailoring declares; it does not judge whether the scripts do it, or the evidence shows it. That is
the reviewer's part.

## In CI

They take seconds and need no build.

`flags` depends on the code alone: add it to the checks of a change.

`expired` and `release` depend on the date, and `release` on a trial only a person can make: run them on a schedule,
once a week, where a failure reaches the owners of the flags and who releases. They never block merges: an urgent fix
would wait for a clean-up.

When the project has no CI, do not choose one for it: give the commands in the reply, as checks nobody runs yet, and
propose who runs them and when.

Which changes run a job and which jobs block a merge are the pipeline's design (EFF-1). When the project has
`.ops-skills/delivery.md`, declare the job of `flags` there, among its `gates`.
