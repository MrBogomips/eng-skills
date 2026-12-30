---
name: observability
description: "Makes services observable: one declared log contract, one identifier that follows a request across services and queues, no personal data or secrets in telemetry, service objectives (SLOs) with error budgets and alerts. Use to set up or review logging, tracing, metrics, SLOs or alerts, when a request cannot be followed across services, or to describe what a system logs and measures today. A setup creates `.ops-skills/observability.md`. Not for finding the cause of one bug or incident, runbooks (incident-readiness), load tests and tuning (performance-engineering), or a site's web analytics."
metadata:
  minimum-model: Sonnet class or above
---

# Observability

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already know structured logging, OpenTelemetry and burn-rate alerts: apply them as usual. This skill fixes what
changes from one run to the next: field names that differ between services and are written nowhere, a correlation
verified once by hand, objectives and alerts that rest on metrics nobody emits, reports with a new shape each time.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them, and never
change a severity. Paths to the skill's own files are relative to this skill's folder; every other path is relative
to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill observability`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill observability --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. The mode is one word: `setup`, `objectives`, `review` or
`survey`, the first row below that matches. If it prints nothing, there is no run to record.

| The request | Do |
|---|---|
| Set up or change logs, tracing or metrics | sections 1, 2, 3 and 5 |
| Define or revise objectives and alerts | sections 1 and 4, then 3 for the `objectives` check only, then 5 |
| Review what is there | section 6 |
| Describe what is there | section 7 |

## 1. Tailoring

Read `.ops-skills/observability.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/observability.md](assets/observability.md), whose comments say what each key means and whose values are
examples: write only the values the repository shows, and tell the user. The file is committed with the project. Ask
once, in one question, for what the repository cannot show: the products that receive the telemetry, retention, and
which fields are personal or secret when the project has no classification. With nobody to ask, leave the unknown keys
out and list them in the reply as open choices. `sensitive` is the exception: fill it with the personal and secret
fields the code shows, and list them as to be confirmed.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule. Read the project's accepted decisions on these rules before you design.

## 2. Logs and correlation

1. Read the project's own references in `pattern_refs`, when it has any, and follow them.
2. Declare the contract before the code: `fields`, `services` and `sensitive` as
   [log-contract](references/patterns/log-contract.md) says.
3. Carry the identifier over every boundary that [correlation](references/patterns/correlation.md) lists, and
   declare at least one flow, from the edge to the last effect, asynchronous work included.
4. Take sensitive values out of logs, labels and span attributes, framework logs included. Say in the reply which
   secrets were being logged: they need rotating. A function that hashes or masks a value goes in `redactors`.
5. Read a line that each service really writes, and map its field names in `services[].fields`. Names differ
   between frameworks: the map is what makes a search work on both sides.

Emit a metric for each effect the objectives count, successes and failures apart, with labels from a closed set
(OPS-O6). When the project has no objectives yet, add only the metrics the user asked for, and say in the reply
which effects have no measure. The wording of a message, beyond the constant template of OPS-O4, belongs to the
project's writing rules.

## 3. Checks

Copy [scripts/observability.py](scripts/observability.py) to `.ops-skills/scripts/observability.py` and add to CI the
checks whose input exists, as [references/checks.md](references/checks.md) says: a check with no input fails every
run. Name in the reply the ones left out and what would bring them in. `log-trail` reads the logs of a test
that runs the declared flow through the real broker or transport: write that test, or extend the project's
integration test, so that it leaves one log file per service. A correlation checked once by hand is lost at the
next change, and nobody notices until an incident. When the test cannot run here, write it all the same and report
`log-trail` as not run.

## 4. Objectives and alerts

Write the objectives in the project's file (`objectives_file`), in place, in the form of
[assets/objectives.md](assets/objectives.md): the front matter is what the check reads, the body is for people.

- **Indicator**: look for failures it hides, such as an error page served with status 200, and either count them as
  bad or name them in the body. A latency indicator counts events answered within a threshold in production; take
  the threshold from the project's performance targets, or mark it provisional.
- **Target**: keep one the project already has. Otherwise propose one, `basis: provisional`, never presented as
  measured. A number needs data or a person's agreement to change basis.
- **State**: `live` only when the code emits and exports the source, with its `path:line` and commit. Otherwise
  `pending`, with what is missing: an alert on a metric that does not exist looks like a quiet service.
- **Budget policy**: one sentence on what stops when a budget is spent. The team agrees on it; propose it as open.
- **Alerts**: keep the template's burn rates unless the check says one can never fire.

Write alert rules for a product only when `telemetry_products` names it, and only for `live` indicators. Otherwise the
thresholds that the `objectives` check prints are the specification.

## 5. Close a change

Run every check that can run; fix what fails and run it again. Then reply with: what changed, the outcome of each
check (`passed`, `failed`, `not run` and why), the open choices, and the decisions to record, offered to the `adr`
skill when it is installed. Propose the project's references for the patterns it adopted, as
[references/patterns/README.md](references/patterns/README.md) says.

## 6. Review

Run the checks that can run, from this skill's copy when the project has none. With no tailoring, fill a draft in a
temporary folder outside the project and pass it with `--tailoring`: a review writes nothing in the project. Then
hand the review to the `delivery-reviewer` agent with: scope `observability`, the repository root, the tailoring
path (saying so when it is your draft), the folder of captured logs if any, the decisions folder if any, the base ref
if any, and the checks' outputs, not your own assessment. Give its
report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
A secret in a log is a row of the table like any other: name the field and the place, never copy the value, nor a
person's data. If you saw one, add after the report, below a horizontal line, one sentence that says where it is and
offers a review, with no advice on what to do about it.

## Example

A car park has a gate service and a billing service joined by a queue. The setup declares `trace_id` in the
contract, maps it to `Scopes.*.TraceId` for the gate and `traceId` for billing, and declares the flow `exit` with
two steps, "Exit recorded" and "Receipt sent". The integration test drives an exit with the plate `ZZ999ZZ`, listed
in `canaries`, and leaves two log files. `log-trail` fails: "Receipt sent" is written by a pool thread without the
identifier. The context is carried to the pool, the check passes, and the reply lists retention as an open choice.
