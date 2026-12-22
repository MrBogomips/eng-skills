---
checks:
  - id: log-source
    run: "python3 .ops-skills/scripts/observability.py source"
    rules: [OPS-O3, OPS-O4]
  - id: log-trail
    run: "python3 .ops-skills/scripts/observability.py trail --logs artifacts/logs"
    rules: [OPS-O1, OPS-O2, OPS-O3]
  - id: objectives
    run: "python3 .ops-skills/scripts/observability.py objectives"
    rules: [OPS-O7, OPS-O8, OPS-O9]
---

# Executable checks

The three checks are subcommands of one script, which the skill copies into the project. They read the tailoring
file, `.ops-skills/observability.md` (`--tailoring` for another path). Python 3.9 or later and PyYAML.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of
the reviewer's report, `source: check`. A value found where it must not be is never printed.

## What each check sees

| Check | Finds | Does not see | Not run when |
|---|---|---|---|
| `log-source` | Names in `sensitive` that reach a log call, the logging context, a metric label or a span attribute; values built into a message. | Values under another name, a whole object passed to the log, framework logs. | A declared service has no folder or no source file, or a stack other than `dotnet` and `java`. |
| `log-trail` | A flow whose steps do not share one `trace_id`; lines that miss a field of the contract or are not JSON; a sensitive field or a canary value anywhere in the logs. | Flows that are not declared. | A log file is missing or empty, no flow is declared, or `log_format` is `plain-text`. |
| `objectives` | An objective with a missing part; a `live` indicator that names no line; an alert that can never fire. Prints the threshold of every alert. | Whether the indicator is the right one, and whether the metric is exported. | There is no objectives file. |

## When each one runs

Sized to the change (EFF-1), and all of them in full on every push to the integration branch:

- `log-source`: on every pull request that touches a service. It takes seconds.
- `log-trail`: after the integration test that runs the flows, whenever that test runs. The test writes the output of
  each service to `artifacts/logs/<service>.log`, with the service names of the tailoring, and uses the values of
  `canaries` for the sensitive fields. Any folder will do: change `--logs`.
- `objectives`: when the objectives file, the tailoring or a service changes, since `emitted_at` points into the code.

`inventory` is a fourth subcommand, for the survey. It is not a check: it lists log, context, metric and span calls with
their place and always succeeds when it can read the source.
