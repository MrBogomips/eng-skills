# Survey of the conventions

The survey describes, with evidence, and judges nothing: no findings, no severities, no "gap", "should" or "missing", no
advice. Every reference is `path:line`.

Look for: documents for contributors and agents; `.editorconfig`, `Directory.Build.props`, analyzers in project files,
Checkstyle, Spotless, Error Prone, linters and formatters of each language; what CI and the build run; suppressions;
solution, parent and workspace files; then the code: names, folders, how a unit of each kind is made, errors, time,
identifiers, money, tests.

A convention is listed when two places show it, or a document states it. What a single place shows has "one example" in
*Followed*.

Fixed sections, in this order, headings and column names in English, the content in the tailoring's `language` or,
without one, in the language of the request. A section with nothing to show says "none found" and what was searched.

```markdown
# Conventions survey: {system}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Guide: {path, or none} · Tailoring: {path, or none}

## Parts

| Folder | Holds | Built and tested by | In CI | Where |
|---|---|---|---|---|

## Tools

| Tool | Checks | Configured at | Run by |
|---|---|---|---|

## Conventions

| Convention | Said at | Seen at | Followed | Kept by |
|---|---|---|---|---|

{"Said at": the document, or "not written". "Followed": everywhere, or the count and the places that differ. "Kept by":
the tool, or "nothing".}

## Turned off

| Rule | Where | Reason given |
|---|---|---|

## Coverage

Read in full: … · Sampled: … · Not read: …
```
