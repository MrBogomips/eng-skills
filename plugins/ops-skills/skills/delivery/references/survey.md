# Survey of an existing pipeline

Contents: Header · Sections and rows · What the survey proposes · A question about one part · Something at risk.

The survey describes the pipeline and the branches as they are, with evidence, and judges nothing: no findings, no
severities, no "should", no first things to fix. It is the starting point for the tailoring file and for a review. Every
reference is `path:line`.

## Header

```markdown
# Pipeline survey

Commit: <git rev-parse HEAD> · Date: <YYYY-MM-DD> · Integration branch: <name>
Read in full: <files> · Sampled: <files> · Not read: <files or settings, with the reason>
```

Branch rules come from `gh api`. When `gh` is missing or lacks the rights, write them under "Not read" and "not read"
in the rows that depend on them.

## Sections and rows

Fixed sections, in this order. A section with nothing to show says "none found" with what was searched.

### Workflows

| Workflow | Triggers | Workflow-level filters | Permissions | Concurrency |
|---|---|---|---|---|

One row per file under the CI folder. Triggers with their branch and path filters as written.

### Jobs

| Job | Where | Runs on | Needs | Condition | Timeout | Continues on error |
|---|---|---|---|---|---|---|

One row per job, `Where` is the job's `path:line`.

### Blocking checks

| Check | Source | Produced by | Blocking |
|---|---|---|---|

The required checks of the integration branch's rules, the aggregate job if any, and any job whose failure stops the
merge. `Source` is the branch rule, the aggregate's `needs` or "not read".

### Secrets and tokens

| Secret or scope | Where | Job | Events that reach it |
|---|---|---|---|

Every `secrets.` reference, `secrets: inherit`, environment with secrets, and every write scope granted.

### Caches

| Writer | Where | Saved from |
|---|---|---|

Explicit cache steps, setup actions with a built-in cache, image build cache exports, third-party actions with a
cache of their own. `Saved from` is the condition as written, or "every run".

### Change scoping

| Mechanism | Where | What it selects |
|---|---|---|

A change detector, an affected-graph command, workflow-level path filters, or "none: every change runs everything".

### Branches and scheduled runs

| Branch or schedule | Trigger | Where | What runs |
|---|---|---|---|

The branches pull requests target or deployments start from, with the jobs each runs, and every `schedule` trigger
with what it runs and against which base ("the whole repository" when it diffs against nothing).

### Protection and approval

| Branch | Change needs | Approved by | Enforced by | Who may bypass |
|---|---|---|---|---|

One row per long-lived branch, those only a document or a workflow names included. `Enforced by` is the ruleset or the
classic protection as read, "a document only, `path:line`", or "not read". Below the table, one line for each: where
new work starts and where it is merged; what a merge into each branch sets off; which versions still get fixes, on
which branch and until when; who can publish.

### Third-party actions

| Action | Reference | Where |
|---|---|---|

`Reference` as written: tag, branch or commit SHA.

## What the survey proposes

The survey may end with a proposed tailoring file (gates and path map as the pipeline is today, plus the values the
repository shows). It is a diff: it is written only after the person agrees.

## A question about one part

A question about the branches, or another single part, gets the header, the sections it touches ("Branches and scheduled
runs" and "Protection and approval" for the branches) and no other section.

## Something at risk

In any survey, if users or secrets are at risk right now, add after the report, below a horizontal line, one sentence
that says where and offers a review, with no advice on what to do about it.
