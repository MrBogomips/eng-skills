# DDD audit: {repository or path}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {modules or paths} · ADRs read: {IDs, or none} · Tailoring: {path, or none}

## Patterns

{One row per tactical pattern the code implements, in the order of the skill's pattern contracts. Describe the
local choice; never judge it.}

| Pattern | Local choice | Reference | Also in |
|---|---|---|---|
| {Aggregate root} | {base class AggregateRoot<TId>, private setters, children through root methods} | {src/Lending/Loan.cs:12} | {2 more modules} |

## Signatures

{For each Reference, its signature only: declaration lines, at most 5, no bodies.}

**{Aggregate root}** · `{src/Lending/Loan.cs:12}`
```{language}
{public sealed class Loan : AggregateRoot<LoanId>}
```

## Variants

{Where one pattern has more than one form in the code: each form with `path:line`, as a fact. Omit the section
when every pattern has one form.}

- {Operation outcome}: {Result<T> in src/Lending/RenewLoan.cs:20; exceptions in src/Members/Suspend.cs:15}

## Not present

{Tactical patterns with no implementation in the scope, one per line.}

## Proposed tailoring

{The diff to `.eng-skills/ddd-architect.md`: `ddd-config` values and Pattern choices from the rows above, and
the Evidence section (pattern, `path:line`, commit). Applied only on the user's yes.}

## Proposed wiring

{Diffs, applied only on the user's yes: one pointer line for `AGENTS.md`; for each project skill or agent that
restates a DDD rule, a pointer to the tailoring instead, and where it contradicts the tailoring. Omit what does
not apply.}

## Coverage

- Read in full: {count, and the folders}
- Sampled: {folders read in part, and how they were chosen, or none}
- Not read: {path, reason} {one per line, or none}
