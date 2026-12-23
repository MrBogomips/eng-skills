# API review: {repository or path}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths, or the diff against base_ref} · Decisions read: {ADR IDs, or none} · Tailoring: {path, or inferred} · Verdict: **{clean | N findings: H high, M medium, L low}**

## Findings

| # | Severity | Rule | Where | Finding | Fix |
|---|---|---|---|---|---|
| 1 | {high} | {API-C2} | {contract/openapi.json:161} | {what is wrong, with the quoted code or contract} | {the change, or "decision needed: #n"} |

## Checks

| Check | Outcome | Findings |
|---|---|---|
| contract-drift | {passed / failed / not run: reason} | {#n, or —} |
| contract-compat | {passed / failed / not run: reason} | {#n, or —} |
| error-format | {passed / failed / not run: reason} | {#n, or —} |
| message-contract | {passed / failed / not run: reason} | {#n, or —} |

{"not applicable" for the checks of a part the service does not have.}

## Mentoring

{One entry per finding, same number. Two short lines each.}

**#1 · {API-C2}**
- Why it matters: {which consumer breaks, and how}
- Next step: {the smallest step that moves toward the rule}

## Strengths

{Good practices observed, one line each with `path:line`, so they are kept when the findings are fixed.}

## Waived by the project

| Rule | ADR | Where it applies |
|---|---|---|
| {API-S4} | {0007} | {src/Reports/ExportEndpoints.cs:12} |

{Omit the section when no accepted ADR with `realizes` on a rule covers code in the scope.}

## Decisions needed

{Only what a person must decide before a fix, one line each with the options. Omit the section when empty.}

1. {Question}: (A) {option}; (B) {option}.

## Coverage

- Read in full: {count, and the folders}
- Sampled: {folders read in part, and how they were chosen, or none}
- Not read: {path, reason} {one per line, or none}

```yaml
findings:
  - {n: 1, source: {reviewer | check}, severity: {high}, rule: {API-C2}, where: "{contract/openapi.json:161}", waived_by: null}
verdict: {high: {H}, medium: {M}, low: {L}}
not_run: [{check ids that did not run, or empty}]
```
