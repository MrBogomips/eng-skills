# Observability rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted
decision whose `realizes` lists a rule adopts, specializes or waives it: a review then reports the case under
*Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not a
waiver.

Severity: **high** exposes a secret or a person's data; **medium** leaves a failure unseen, or impossible to follow
or to judge; **low** makes the telemetry harder or dearer to use.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-1` selection by what the change touches, `EFF-4`
repetitive work done by a script; `—`: none). *Variants* names the tailoring key of `.ops-skills/observability.md` (`—`: none). *Verified by* says how: `check
<id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion.

## Logs and correlation

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-O1 | medium | One identifier follows a request from the edge to every log line it causes, across HTTP calls, messages and work moved to another thread. A consumer continues the identifier it receives and never makes up its own. | Systems with more than one service, or with asynchronous work. Not to start-up lines, nor to scheduled jobs, which start an identifier of their own. | `correlation`: `trace-context` or `header` | check `log-trail` on the declared flows; review: every publisher, consumer, outgoing client and executor passes the context on. | EFF-1 |
| OPS-O2 | medium | Every service writes the declared log contract: the same fields and levels, ISO 8601 timestamps in UTC, one object per line; where a framework names a field its own way, the tailoring maps it. | Services whose logs are collected. Not to command-line output for people. | `log_format`: `structured` or `plain-text` (then the fields are positions of one declared pattern, by review only); `levels` | check `log-trail`; review: the logging configuration against `fields` and `services[].fields`. | EFF-4 |
| OPS-O3 | high | No secret and no personal data in logs, in the logging context, in metric labels or in span attributes, those written by frameworks included (a URL that carries an identifier in its path). | All telemetry. What is personal or secret comes from the project's data classification; what is personal also from the census of `data-protection`, of the `sec-skills` plugin, when the project has one. Not to opaque identifiers that lead to a person only through the application's own store. | `sensitive`, `redactors`, `canaries` | checks `log-source` and `log-trail`; review: framework loggers and instrumentation that record URLs, headers or bodies; whole objects, and values under another name, passed to a log, a label or a span; every log, label and span call of a service whose stack `log-source` does not read. | EFF-1, EFF-4 |
| OPS-O4 | low | A log message is a constant template, and its values are fields. | Application logs. | — | check `log-source`; review, for a stack the check does not read: a value built into the message. | EFF-4 |
| OPS-O5 | medium | A failure is logged once, where it is handled, with its cause and the identifier of the item it hit. | Handlers of errors: `catch`, error callbacks, message listeners, asynchronous tasks. Not to a failure rethrown to a caller that logs it. | — | review: a handler that drops the exception or the identifier; the same failure logged at several levels. | — |

## Metrics and objectives

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-O6 | medium | The values of a metric label come from a small, closed set. | Every custom metric and every framework metric with added labels. | — | review: a label fed by an identifier, a raw URL, a message or free text. A label with personal data is a finding of OPS-O3; its number of values, when unbounded, is one of this rule. | — |
| OPS-O7 | medium | Every indicator and every alert rests on a source the system emits and exports. One that does not exist yet is declared `pending`, and has no rule in an alerting product. | Objectives and alert rules. | `telemetry`: `opentelemetry`, `vendor-agent` or `none` (then every indicator is `pending`) | check `objectives` for the declared place; review: the source is exported, not only recorded in memory. | EFF-4 |
| OPS-O8 | medium | A service objective states good events over valid events, their source, a target, a window, whether the target is measured, agreed or provisional, and the policy for a spent budget. | Services with users or with consumers in another team. Not to internal tools whose owner recorded that they have none. | `objectives_file` | check `objectives`; review: the indicator does not count a known failure as good. | EFF-4 |
| OPS-O9 | medium | An alert that pages a person fires on the burn of an error budget, over a long and a short window. Causes open a ticket. | Alerts on services with objectives. Not to the loss of the telemetry itself, which may page. | — | check `objectives`; review: the alert rules in the repository. | EFF-4 |
| OPS-O10 | low | Trace sampling, log retention and the products that receive the telemetry are declared choices. | Projects whose telemetry leaves the process. | `trace_sampling_percent`, `log_retention_days`, `telemetry_stack`, `telemetry_products` | review: the keys are present, and the configuration agrees with them where it is in the repository. | — |
