# Survey of the changes in progress

The survey describes, with evidence, and judges nothing: no findings, no severities, no "should", no word on what could
go wrong. Every reference is `path:line`.

Look for: plans in the folder `plans`; `@Deprecated`, `@deprecated`, `[Obsolete]`, `deprecated: true`; comments with
"remove", "until", "legacy", "old", "temporary", "TODO"; two columns, operations or functions for one thing; double
writes; triggers that copy one column to another; flags that choose between two ways; versions in paths and names.

Run `python3 <this skill's folder>/scripts/change_plans.py --root <project>` when the project has a tailoring, and take
its list of plans.

Fixed sections, in this order, headings and column names in English, the content in the tailoring's `language` or,
without one, in the language of the request. A section with nothing to show says "none found" and what was searched.

```markdown
# Changes in progress: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {identifiers, or none} · Tailoring: {path, or none}

## Changes

| # | Old form | New form | Phase | Plan | Owner | Removal | Condition |
|---|---|---|---|---|---|---|---|

{"Phase": what the code shows, add, move or remove. "Removal": the date or the words written, "past" beside a date
that is past, or "not written". "Owner" and "Condition": "not written" when they are not.}

## What is still there

| # | Where | What |
|---|---|---|

{Each place of the old form: column, field, write, read, operation, note.}

## Who uses the old forms

| # | Who | Shown by |
|---|---|---|

## Coverage

Read in full: … · Sampled: … · Not read: …
```
