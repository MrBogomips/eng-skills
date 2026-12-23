# Survey of the tests

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", "should" or "missing", no
bug, no word on whether a double is right. Every reference is `path:line`. A skipped test past its date is given with
its date and no comment.

Fixed sections, in this order, headings and column names in English, the content in the tailoring's `language` or,
without one, in the language of the request. A section with nothing to show says "none found" and what was searched.

```markdown
# Test survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Tests by level

| Level | Where | Stack and tools | Tests | Skipped | Runs in |
|---|---|---|---|---|---|

{Levels: unit, integration, contract, end to end, architecture. By what the test touches, not by its folder. Counts from
the script for C# and Java, "by reading" for the rest. The C# and Java rows add up to the script's totals.}

## Tests

| Class | Where | Tests | What they check |
|---|---|---|---|

{One row per class.}

## Skipped

| Test | Where | Reason given | Date given |
|---|---|---|---|

## What is replaced

| Replaced | By | In | What the real one does that this does not |
|---|---|---|---|

{The last column is a fact about the tool, such as "an in-memory provider does not apply unique indexes".}

## Isolation and test data

| Aspect | How | Where |
|---|---|---|

{State shared between tests, clock, containers, builders, fixtures, copies of real data.}

## Not present

{What was looked for and not found, one line each: levels, real dependencies in tests, builders, property tests,
mutation testing, a document that says how to test.}

## Coverage

Read in full: … · Sampled: … · Not read: … · Tests run: {no, or which}
```
