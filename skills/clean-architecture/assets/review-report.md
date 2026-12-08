# Application architecture review: {repository or path}

{YYYY-MM-DD} · Scope: {modules or paths} · ADRs read: {IDs, or none} · Tailoring: {path, or inferred} · Verdict: **{clean | N findings: H high, M medium, L low}**

## Findings

| # | Severity | Rule | Where | Finding | Fix |
|---|---|---|---|---|---|
| 1 | {medium} | {CA-A2} | {src/Lending/RenewLoan.cs:18} | {what is wrong, with the quoted code} | {the change, or "decision needed: #n"} |

## Mentoring

{One entry per finding, same number. Three short lines each; the pattern only when the skill has a contract for it.}

**#1 · {CA-A2}**
- Why it matters: {the principle, and what it costs in this code: the change or failure it invites}
- Next step: {the smallest step that moves toward the rule, which can be less than the full fix}
- Pattern: {pattern name, e.g. Pipeline behaviour, or —}

## Strengths

{Good practices observed, one line each with `path:line`, so they are kept when the findings are fixed.}

## Waived by the project

| Rule | ADR | Where it applies |
|---|---|---|
| {CA-D3} | {0004} | {src/Notices/SendReminder.cs:20} |

{Omit the section when no accepted ADR lists in `realizes` a rule that the code touches. A proposed ADR is never listed here.}

## Decisions needed

{Only what a person must decide before a fix, one line each with the options. Omit the section when empty.}

1. {Question}: (A) {option}; (B) {option}.

## Coverage

- Read in full: {count, and the folders}
- Sampled: {folders read in part, and how they were chosen, or none}
- Not read: {path, reason} {one per line, or none}

## Out of scope

{Only with a domain model: high-severity defects of `DDD-` rules, one line each with `path:line`, for `ddd-reviewer`. Omit the section otherwise.}
