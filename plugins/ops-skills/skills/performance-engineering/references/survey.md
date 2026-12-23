# Survey of how performance is measured

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", no "should", no first
things to fix. Every reference is `path:line`. Say what a library does when nobody sets it only as "by default", never
as something read in the repository, and say whether you checked it or know it.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Performance survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## What people wait for

| What | Who, how many at once | Data | Stated in |
|---|---|---|---|

## Objectives

| What | Percentile and limit | Load | Environment | Where |
|---|---|---|---|---|

## Measurements

| What is measured | How: requests, at once, repeats | On what: machine, database, data | What is kept | When it runs | Where |
|---|---|---|---|---|---|

## What the kept numbers hold

| Series | Runs | Lowest, median, highest | From, to |
|---|---|---|---|

## What each measured or slow path does

| Path | Calls to the database or to services, for how many rows | Where |
|---|---|---|

## Not present

{What was looked for and not found, one line each.}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
