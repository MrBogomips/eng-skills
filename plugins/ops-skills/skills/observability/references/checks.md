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
file, `.ops-skills/observability.md` (`--tailoring` for another path). They need Python 3.9 or later and
PyYAML. In CI, add `python3 -m pip install pyyaml` before them when the runner's Python lacks it. A review installs
nothing: without PyYAML the check exits 2 and is reported as not run.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such, and in CI it fails the job: it is never read as passed. The output ends with the findings block of
the reviewer's report, `source: check`. A value found where it must not be is never printed.

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to
`ops-skills.jsonl` there, with the check's outcome and duration only.

## What each check sees

| Check | Finds | Does not see | Not run when |
|---|---|---|---|
| `log-source` | Names in `sensitive` that reach a log call, the logging context, a metric label or a span attribute; values built into a message. | Values under another name, a whole object passed to the log, framework logs, a project's own wrapper around the logger. A sensitive name followed by `id`, `hash`, `count` or another word that changes what the value is does not count; followed by `number`, `address`, `value` or `text`, it does. | A covered service has no folder or no source file, no service is covered, or the tailoring has no `sensitive` list. A service on a stack other than `dotnet` and `java` is named in a notice and not read. |
| `log-trail` | A flow whose steps do not share one `trace_id`; lines that miss a field of the contract, have an undeclared level, a time not in UTC, or are not JSON; a sensitive field or a canary value in the log of any declared service. | Flows that are not declared. | The log of a declared service is missing or empty, no flow is declared, a canary is not written between quotes, or `log_format` is `plain-text`. |
| `objectives` | An objective with a missing part; a `live` indicator that names no line and commit; an alert that can never fire. Prints the threshold of every alert. | Whether the indicator is the right one, and whether the metric is exported. | `objectives_file` is not declared, or the file is not there. |

## In CI

Add a check only once its input exists: `log-source` with the first covered service, `log-trail` with the test that
captures the logs, `objectives` with the objectives file. A check left out is named in the reply, never silent.

- `log-trail` runs right after the test that drives the flows, in the same job. The test writes the output of every
  declared service to `artifacts/logs/<service>.log`, with the service names of the tailoring, and uses the values of
  `canaries` for the sensitive fields. For another folder, change `--logs`.
- `log-source` and `objectives` take seconds and need no build. `emitted_at` points into the code, so `objectives`
  depends on the services too.

Which changes run a job, where the full run stays and which jobs block a merge are the pipeline's design (EFF-1). When
the project has `.ops-skills/delivery.md`, declare the new jobs there, among its `gates`. Otherwise add them as plain
jobs that run on every change, with no path filter: a blocking check that a filter skips blocks nothing.
