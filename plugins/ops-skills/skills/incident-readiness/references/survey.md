# Survey of how incidents are handled

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", no "should", no first
things to fix. Every reference is `path:line`. Say what a product does when nobody sets it only as "by default", never
as something read in the repository, and say whether you checked it or know it.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Incident readiness survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Alarms

| Alarm | Goes off when | Reaches | Hours | Runbook | Where |
|---|---|---|---|---|---|

{One row for every alarm, those that wake nobody included. Runbook: its path, "names one that is not in the repository",
or "none".}

## Way of a page

| Step | What it does | If it fails | Last use or trial on record | Where |
|---|---|---|---|---|

## Runbooks

| Runbook | Alarm it names | What it does, in short | Names not found in the repository | Last trial on record |
|---|---|---|---|---|

## Who is on call, and the severity scale

| Fact | Stated in |
|---|---|

## Past incidents

| Date | What happened | Analysis | Actions: done, open, state not stated | Where |
|---|---|---|---|---|

## Limits stated by the project

| Limit | Stated in |
|---|---|

## Not present

{What was looked for and not found, one line each.}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
