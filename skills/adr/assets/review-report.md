# ADR register review: {register path}

{YYYY-MM-DD} · {N} active ADRs, {A} archived · Verdict: **{clean | N findings: H high, M medium, L low}**

## Index check

`adr_index.py check`: {clean | the lines it printed, grouped}

## Findings

| # | Severity | Criterion | Where | Finding | Fix |
|---|---|---|---|---|---|
| 1 | {high} | {ADR-R1} | {docs/adr/0012-x.md:9} | {what is wrong, with the quoted evidence} | {the change, or "decision needed: #n"} |

## Mentoring

{One entry per finding, same number. Three short lines each.}

**#1 · {ADR-R1}**
- Why it matters: {what the defect costs this register: a reader or an agent misled, a decision lost}
- Next step: {the smallest step that fixes it, which can be less than the full fix}

## Strengths

{Good practices of the register worth keeping, one line each with `path:line`.}

## Decisions needed

{Only what a person must decide before a fix, one line each with the options. Omit the section when empty.}

1. {Question}: (A) {option}; (B) {option}.

## Template gaps

{Only when the project has its own template: the criteria it has no place for and what each loses.
Changing the template is the project's decision. Omit the section otherwise.}

## Coverage

- Read in full: {count of active ADRs, and the index}
- Sampled: {archived ADRs read, and how they were chosen, or none}
- Not read: {path, reason} {one per line, or none}
