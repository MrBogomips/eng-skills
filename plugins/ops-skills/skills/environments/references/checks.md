---
checks:
  - id: settings
    run: "python3 .ops-skills/scripts/environments.py settings"
    rules: [OPS-E1, OPS-E2, OPS-E3, OPS-E4, OPS-E5]
  - id: choices
    run: "python3 .ops-skills/scripts/environments.py choices"
    rules: [OPS-E8, OPS-E9]
---

# Executable checks

Both checks are subcommands of one script, which the skill copies into the project. They read the tailoring file,
`.ops-skills/environments.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI, add
`python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of
the reviewer's report, `source: check`. The value of a setting is never printed.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there, with the check's outcome and duration only.

## What each check sees

| Check | Finds | Does not see | Not run when |
|---|---|---|---|
| `settings` | A setting the code names that an environment does not give; a value that is only in the code; a secret's value in a settings file or in the default of a Terraform variable; a setting of `isolated` that leads to the same place in two environments; a test on the environment's name. | Settings whose name the code builds, and those bound as a section that no environment gives; what a store really holds; secrets under a name that does not tell and is not in `secrets`; infrastructure code other than the defaults of Terraform variables; Helm templates. | No service is covered (`dotnet`, `java`), a declared folder or file is missing or not valid, or the tailoring has no `isolated` list. A service on another stack is named in a notice and not read. |
| `choices` | One of the seven choices missing, or without reason, discarded alternatives or `reopen_when`; an open one that does not say what is missing; a cost line without basis, or without source and date when it is a price; a total above the limit. Prints the total. | Whether the reason is good, whether a price is right, and what runs but is not in the list. | The tailoring has no `choices`. |

`table` is a third command, not a check: it prints where each setting comes from in each environment, for the survey.

## In CI

Both take seconds and need no build. `settings` depends on the services' code, their settings files, the files of the
environments and the infrastructure code; `choices` on the tailoring file. Add `settings` once it passes, and
`choices` once the choices are written.

Which changes run a job, where the full run stays and which jobs block a merge are the pipeline's design (EFF-1). When
the project has `.ops-skills/delivery.md`, declare the new jobs there, among its `gates`. Otherwise add them as plain
jobs that run on every change, with no path filter: a blocking check that a filter skips blocks nothing.
