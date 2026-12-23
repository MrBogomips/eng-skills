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

Both checks are subcommands of `environments.py`, which the skill copies into the project with `settings_sources.py`. They read the tailoring file,
`.ops-skills/environments.md` (`--tailoring` for another path). They need Python 3.9 or later and PyYAML. In CI, add
`python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs nothing: without
PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of
the reviewer's report, `source: check`. The value of a setting is never printed. A `notice:` line says what the check
did not read or compare: that part is not verified, even when the check passed.

A finding listed in `known` is still printed, and does not count for the exit status: this is how a project with old
findings gets the check into CI. When two services have the same finding, each needs its own entry, with its `service`. When its entry names an accepted decision, `waived_by` carries it. The list only gets
shorter: a notice names the entries that match nothing any more.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there, with the check's outcome and duration only.

## What each check sees

| Check | Finds | Does not see | Not run when |
|---|---|---|---|
| `settings` | A setting the code names, one by one or through an options class, that an environment does not give, gives empty, or takes from a variable nothing gives; a value that is only in the code; a secret's value in a settings file, in the default of a Terraform variable or in a `.tfvars` file; a setting of `isolated` that leads where production's does; a test on the environment's name. | A name the code builds; a setting read from an object not recognised as the configuration, and an options class whose name several types share (a notice names both); a member of an options class whose type is the class itself; an environment that runs on a value of the common file meant for another; a default left in the code when the files give the value; what a store really holds; secrets in code, in Dockerfiles, or under a name that does not tell and is not in `secrets`; `env_file` and `extends` of Compose, `envFrom` of Kubernetes (every service gets the data of a ConfigMap of the file), Helm templates. In a Java service, a `.properties` or a YAML file that is neither Compose nor Kubernetes is read as a file of Spring. | No setting is recognised in a service that has no `reads`, a declared folder or file is missing or not valid, the tailoring has no `isolated` list, or it has one and marks no environment with `production: true`. |
| `choices` | One of the seven choices missing, incomplete or with an unknown option; an open one that does not say what is missing; a cost line without environment or basis, or a price without source and date; an environment with no cost line; a total above the limit. Prints the total. | Whether the reason is good, whether a price is right, and what runs but is not in the list. | The tailoring has no `choices`. |

`table` is a third command, not a check: it prints where each setting comes from in each environment, for the survey.

## In CI

Both take seconds and need no build. `settings` depends on the services' code, their settings files, the files of the
environments and the infrastructure code; `choices` on the tailoring file. Add `settings` with a change
to the settings, and `choices` when the user wants it there.

Which changes run a job, where the full run stays and which jobs block a merge are the pipeline's design (EFF-1). When
the project has `.ops-skills/delivery.md`, declare the new jobs there, among its `gates`. Otherwise add them as plain
jobs that run on every change, with no path filter: a blocking check that a filter skips blocks nothing.
