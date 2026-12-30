---
summary: Sets up, checks and reviews what services log and measure - one log contract, requests that can be followed, no personal data in telemetry, service objectives with error budgets.
---

# observability

Sets up logs, correlation, metrics and service objectives for one or more services, and leaves checks that keep
them true. It can also review what is there against fixed rules, or describe it without judging.

## Why

The first setup is rarely the problem. A month later one service writes `traceId` and the other `Scopes[].TraceId`, a
new worker drops the identifier, a phone number becomes a metric label, and an alarm watches a metric nobody exports.
This skill writes the choices down in a file and checks them: the field names and where each service writes them, the
flows that must be followed end to end, the fields that never leave the application, and the line of code each live
indicator comes from. Whether the metric is really exported is left to the review.

## Use cases

### Follow a request

- **Context:** an order reaches the warehouse service with another identifier, and support cannot connect the two.
- **Action:** ask to make an order traceable across the services.
- **Result:** one identifier in the logs of both, and a test that fails when a change loses it.

### Prepare a release

- **Context:** the services go live soon, and nobody has looked at what they log.
- **Action:** ask for a review of logging and monitoring.
- **Result:** findings with fixed severities and `path:line`, personal data and secrets first.

### Define objectives

- **Context:** the only target is a sentence, "99.9% available".
- **Action:** ask for service objectives and alarms.
- **Result:** good over valid events, a window, an error budget with its policy, and alarm thresholds a script
  computes.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
We can't follow an order from the shop API to the warehouse service in the logs.
Review the logging and monitoring of these services before we go live.
We need SLOs and sensible alerts for this API.
What do these services log, and what do we measure today?
```

The checks it leaves in the project run from its root:

```sh
python3 .ops-skills/scripts/observability.py source
python3 .ops-skills/scripts/observability.py trail --logs artifacts/logs
python3 .ops-skills/scripts/observability.py objectives
```

## Configuration

The keys are in the YAML front matter of `.ops-skills/observability.md`, or of the path the project's `AGENTS.md` /
`CLAUDE.md` gives. The skill creates the file when it sets up or changes logs, tracing or metrics, or defines
objectives. It writes what the repository shows, asks once for the rest, and leaves out what nobody knows. The file is
committed with the project.

| Key | What it sets |
|---|---|
| `log_format`, `telemetry`, `telemetry_stack`, `telemetry_products` | how services log and what receives the telemetry; alert rules are written only for a product named here |
| `correlation` | how the identifier travels: W3C headers or a header of yours |
| `fields`, `levels`, `production_level` | the log contract: the names every line carries, the levels allowed and the lowest one in production |
| `services` | each service, its folder and stack, and where it writes each field |
| `flows` | what must be followed end to end, step by step |
| `sensitive`, `redactors`, `canaries` | the fields that never reach telemetry, the functions that mask them, and the made-up values the test looks for. Without `sensitive`, `log-source` does not run |
| `trace_sampling_percent`, `log_retention_days` | share of traces and days of logs kept |
| `objectives_file`, `pattern_refs` | where the objectives and the code references are, by default `docs/slo.md` and `docs/patterns` |

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
script adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/observability.md`, written by the skill, see [Configuration](#configuration). A review
  writes nothing in the project; a survey may propose the file, and writes it only if you agree.
- **Changes**: the code that logs and measures, and a test that runs a flow and saves the logs.
- **Check script**: `.ops-skills/scripts/observability.py`, copied by the skill. CI gets only the checks whose input
  exists; when the project has `.ops-skills/delivery.md`, the new jobs are declared there, among its `gates`.
- **Checks**: exit 0 passed, 1 failed, 2 not run.

  | Check | Command | Fails when |
  |---|---|---|
  | `log-source` | `source` | a sensitive field reaches a log, a metric label or a span; a value is built into a message |
  | `log-trail` | `trail` | a flow loses its identifier; a line breaks the contract; a test value leaks |
  | `objectives` | `objectives` | an objective lacks a part; a live indicator names no line of code; an alarm can never fire |

- **Objectives file**: the one `objectives_file` names, `docs/slo.md` in the template, written by the skill.
- **Review**: findings with rules `OPS-O1` to `OPS-O10`, fixed severities, and a closing block a script can read.
- **Survey**: a report in a fixed shape, with `path:line`.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.
- For `log-trail`, structured logs, one JSON object per line, and a project test that runs the flow and saves each
  service's output as `<service>.log`.

## Limitations

- `log-source` reads C# and Java. A service in another language is named as not read; `log-trail` and `objectives` work
  with any language.
- `log-source` recognises sensitive fields by name. It does not see a value under another name, a whole object passed
  to the log, or what a framework logs. `log-trail` catches these only when a declared test value or a sensitive field
  name appears in the captured logs.
- It writes alert rules only for a product the project named and only for live indicators; for the others, the
  thresholds that `objectives` prints are the specification. It never says that a proposed target was measured.
- It does not write runbooks, run load tests or look for the cause of one incident.

## Related skills

- **Pairs with**: [`incident-readiness`](../incident-readiness/README.md): writes the runbooks of the alarms defined here.
- **Pairs with**: [`performance-engineering`](../performance-engineering/README.md): sets the limits checked before a release, from which a latency objective can take its threshold.
- **Pairs with**: [`release-rollout`](../release-rollout/README.md): takes from the objectives the number that stops a release.
- **Pairs with**: [`resilience`](../resilience/README.md): decides what happens when a dependency stops; how long logs are kept is decided here.
- **Pairs with**: [`environments`](../environments/README.md): decides where the services run and which settings they get.
- **Pairs with**: [`delivery`](../delivery/README.md): decides which changes run the checks and which jobs block a merge.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): records the choices as decisions, when `eng-skills` is installed.
- **Pairs with**: [`data-protection`](../../../sec-skills/skills/data-protection/README.md), of `sec-skills`: its census says which data is personal, and must stay out of the logs.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews logs, metrics and objectives, read-only.
