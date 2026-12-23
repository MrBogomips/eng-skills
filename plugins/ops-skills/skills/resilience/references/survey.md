# Survey of what happens when something fails

The survey describes, with evidence, and judges nothing: no findings, no severities, no "worst case", no "should", no
first things to fix. Every reference is `path:line`. Say what a library does when nobody sets it only as "by default",
never as something read in the repository, and say whether you checked it or know it.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Resilience survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Dependencies

| Dependency | Used by | Called at | Time limit | Repeated | Test that makes it fail |
|---|---|---|---|---|---|

{One row for everything a service waits for: other services, databases, brokers, mail, storage. "none set; by default
100 s" when only the library decides.}

## When it stops

| Dependency | Refuses or fails | Does not answer | Effects already made | What users see | How it resumes |
|---|---|---|---|---|---|

{The same rows. "Effects already made": what stays done outside when the operation fails here.}

## Data

| Data | Where | Copied by, how often, where to | Copies kept | Last restore on record | Deleted by, after |
|---|---|---|---|---|---|

## Changes to stored data

| Change | Applied by | When a step fails | Way back |
|---|---|---|---|

## Who hears

| Failure | Signal | Reaches |
|---|---|---|

## Limits stated by the project

| Limit | Stated in |
|---|---|

{Loss and time accepted, contracts, closing hours, load.}

## Not present

{What was looked for and not found, one line each.}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
