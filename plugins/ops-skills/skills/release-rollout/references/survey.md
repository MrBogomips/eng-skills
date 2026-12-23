# Survey of how a version reaches its users

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", no "should", no first
things to fix. Every reference is `path:line`. Say what a command or a library does when nobody sets it only as "by
default", never as something read in the repository, and say whether you checked it or know it.

Fixed sections, in this order. A section with nothing to show says "none found" and what was searched.

```markdown
# Release rollout survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Steps of a release

| Step | What it does | Servers or users it reaches | If it fails | Where |
|---|---|---|---|---|

{In the order they run, data changes included.}

## What stops it

| Signal | Tells the new version apart | Number | Who acts | Where |
|---|---|---|---|---|

## Way back

| What goes back | How | Needs | Last trial on record | Where |
|---|---|---|---|---|

{One row each for the code, the data and the flags.}

## Flags

| Flag | Declared at | Kind, owner, until | Read at | Value today | When it is missing |
|---|---|---|---|---|---|

{One row for every flag declared or read.}

## Limits stated by the project

| Limit | Stated in |
|---|---|

## Not present

{What was looked for and not found, one line each.}

## Coverage

Read in full: … · Sampled: … · Not read: …
```
