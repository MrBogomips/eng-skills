---
summary: Sets up, checks and reviews what services log and measure, with one declared log contract, an identifier that follows a request across services and queues, no personal data in telemetry, and service objectives with error budgets.
---

# observability

Sets up logs, correlation, metrics and service objectives for one or more services, and leaves checks that keep
them true. It can also review what is there against fixed rules, or describe it without judging.

## Why

The first setup is rarely the problem. A month later one service writes `traceId` and the other `Scopes[].TraceId`, a
new worker drops the identifier, a phone number becomes a metric label, and an alert watches a metric nobody exports.
This skill writes the choices down in a file and checks them: the field names and where each service writes them, the
flows that must be followed end to end, the fields that never leave the application, and whether each objective's
indicator is live.

## Use cases

- **Follow a request**: an order reaches the warehouse with another identifier, and support cannot connect the two.
- **Prepare a release**: review logging and monitoring against fixed rules, with severities and `path:line`.
- **Define objectives**: turn "99.9% available" into good over valid events, a window, an error budget and alerts.
- **Take stock**: describe what an inherited system logs and measures, before deciding anything.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
We can't follow an order from the shop API to the warehouse service in the logs.
Review the logging and monitoring of these services before we go live.
We need SLOs and sensible alerts for this API.
What do these services log, and what do we measure today?
```

## Inputs and outputs

- **Tailoring file**: `.ops-skills/observability.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives,
  created on first use. Its YAML front matter holds the log contract, the services, the flows, the sensitive fields and
  the telemetry products.
- **Checks**: `scripts/observability.py`, copied into the project as `.ops-skills/scripts/observability.py`. Exit 0
  passed, 1 failed, 2 not run.

  | Check | Reads | Fails when |
  |---|---|---|
  | `log-source` | the source of each service | a sensitive field reaches a log, a metric label or a span; a value is built into a message |
  | `log-trail` | the logs a test captured | a declared flow loses its identifier; a line breaks the contract; a test value leaks |
  | `objectives` | the objectives file | an objective lacks a part; a live indicator names no line of code; an alert can never fire |

- **Objectives file**: `docs/slo.md`, or the one the project already has, with the objectives in its front matter.
- **Rules**: `references/rules.md`, identifiers `OPS-O1` to `OPS-O10` with fixed severities.
- **Review**: the report of the `delivery-reviewer` agent, with a findings table and a closing block a script can read.
- **Survey**: a report in the fixed shape of `references/survey.md`, with `path:line` and no findings.

## Requirements

A model of Sonnet class or above. Python 3.9 or later and PyYAML for the checks. `log-trail` needs a test of the
project that runs the flow and keeps each service's output.

## Limitations

- `log-source` reads C# and Java. A service in another language is named as not read; `log-trail` and `objectives` work
  with any language.
- `log-source` recognises sensitive fields by name: a value under another name is caught only by `log-trail`, through
  the test values the project declares.
- It writes alert rules only for a product the project named, and never says that a proposed target was measured.
- It does not write runbooks, run load tests or look for the cause of one incident.
