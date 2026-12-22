# Survey of what a system logs and measures

The survey describes, with evidence, and judges nothing: no findings, no severities, no "should", no first things to
fix. Every reference is `path:line`. Say what a framework does by default only as "by default", never as something
read in the repository.

Collect the calls with `python3 "${CLAUDE_SKILL_DIR}/scripts/observability.py" inventory`, with one
`--service <name>=<path>` per service when there is no tailoring. For a stack it does not cover, search by hand and
say so in the coverage.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Observability survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Services

| Service | Stack | Log format | Configured at | Levels | Fields on every line |
|---|---|---|---|---|---|

## Log events

| Service | Level | Where | Message | Values it carries |
|---|---|---|---|---|

## Correlation

| Boundary | From | To | Identifier sent | Identifier received |
|---|---|---|---|---|

{One row per HTTP call, message and hand-over to another thread, with path:line on both sides, or "none".}

## Metrics and traces

| Signal | Where | Labels or attributes | Exported to |
|---|---|---|---|

## Objectives and alerts

| Objective or alert | Where | Indicator | Target and window | Source emitted by the code |
|---|---|---|---|---|

## Not present

{What was searched for and not found, one per line.}

## Coverage

Read in full: {…} · Sampled: {…} · Not read: {path, reason}
```

The survey may end with a proposed tailoring file, as a diff. It is written only after the person agrees.
