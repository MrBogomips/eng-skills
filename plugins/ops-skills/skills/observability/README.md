---
summary: Sets up, checks and reviews what services log and measure - one log contract, requests that can be followed, no personal data in telemetry, service objectives with error budgets.
---

# observability

Sets up logs, correlation, metrics and service objectives for one or more services, and leaves checks that keep
them true. It can also review what is there against fixed rules, or describe it without judging.

## Why

The first setup is rarely the problem. A month later one service writes `traceId` and the other `Scopes[].TraceId`, a
new worker drops the identifier, a phone number becomes a metric label, and an alert watches a metric nobody exports.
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
- **Action:** ask for service objectives and alerts.
- **Result:** good over valid events, a window, an error budget with its policy, and alert thresholds a script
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

## Inputs and outputs

- **Tailoring file**: `.ops-skills/observability.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, created
  when you first set up logging or define objectives. A review writes nothing in the project; a survey may propose
  the file, and writes it only if you agree.
- **Checks**, copied into the project. Exit 0 passed, 1 failed, 2 not run.

  | Check | Command | Fails when |
  |---|---|---|
  | `log-source` | `source` | a sensitive field reaches a log, a metric label or a span; a value is built into a message |
  | `log-trail` | `trail` | a flow loses its identifier; a line breaks the contract; a test value leaks |
  | `objectives` | `objectives` | an objective lacks a part; a live indicator names no line of code; an alert can never fire |

- **Objectives file**: `docs/slo.md`, or the one the project already has.
- **Review**: findings with rules `OPS-O1` to `OPS-O10`, fixed severities, and a closing block a script can read.
- **Survey**: a report in a fixed shape, with `path:line` and no findings.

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
