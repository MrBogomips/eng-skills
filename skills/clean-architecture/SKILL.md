---
name: clean-architecture
description: Reviews the architecture of a codebase, DDD or plain CRUD, and steers every new use case, handler or service written in it - clean, hexagonal or onion architecture: dependency rule, ports and adapters, the application layer (transaction ownership through a unit of work, pipeline behaviours or MediatR, command side of CQRS, idempotent consumers, process managers) and SOLID. Use when the user asks for an architecture review of a repository, a service or a module, or a review of its layering, dependencies, handlers or SOLID design, and whenever a use case, a feature, a command handler or a service is to be implemented in an existing codebase, even when the request does not mention architecture. On first use it creates a per-project tailoring file, `.eng-skills/clean-architecture.md`. Not for the domain model itself (aggregates, bounded contexts, events between aggregates: ddd-architect), writing ADRs (adr), general bug hunting, or style and formatting review.
metadata:
  minimum-model: Sonnet class or above
---

# Clean architecture

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

This skill does not teach clean architecture or SOLID: the model knows them. It fixes what unaided work leaves out
or changes from run to run: application code that depends on database error codes, domain decisions taken in a
service that queries the store, commands that return views, a new feature that copies the house anti-patterns
around it without a word, and a review whose shape and severities change every time.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target
project's root.

## 1. Tailoring

Read `.eng-skills/clean-architecture.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. If there is
none, create it from [assets/tailoring.md](assets/tailoring.md), filling what the repository shows (stack,
layout, modules, whether entities or aggregates guard their own invariants (`domain_model`), the forms its pipeline, unit of work and ports take), ask
the user only for what the code does not show, and tell them the file was created. Propose, as a diff the user
accepts or not, one line for the project's `AGENTS.md` (or `CLAUDE.md`): "Use the `clean-architecture` skill for
application-layer work (use cases, handlers, services) and architecture reviews." Implementation requests rarely
name architecture; the line keeps the skill in reach for them in every session. Before a review with no
tailoring, offer to create it the same way: show the inferred values and ask about the uncertain ones; if the
user declines, the review runs on inferred values and says so.

The values are the keys of the file's YAML front matter; keep the keys you do not know, and the Pattern choices and
notes in the body. A file in the earlier form, with the values in a fenced `ca-config` block, is rewritten when the
skill designs or writes: those keys go to the front matter, every value and comment kept and the body left as it
is, and the user is told; `modules` becomes a mapping, one `name: path` line each, and `domain_model` is quoted
(`'yes'`, `'no'`). A review leaves the file as it is, reads the earlier form, and offers the migration at the
end.

The tailoring chooses forms; it never waives a rule. A waiver is a decision, so it lives in an ADR.

Pattern references live in the folder `pattern_refs` names (default `docs/patterns`): one file per adopted
pattern, in the shape of [assets/pattern-reference.md](assets/pattern-reference.md). Before a review or new code,
for each file whose `pattern` is a card of this skill, run `git diff --stat <its commit> -- <its reference
path>`; a reference that changed is a project template that changed: say so and ask the user to look at it before
going on.

## 2. Read the rules and the project's decisions

Read [references/rules.md](references/rules.md) and the project's ADRs (`adr_dir`). An accepted ADR whose
`realizes` lists a rule governs that rule in this project: it adopts, specialises or waives it. A proposed ADR
governs nothing yet. Where a rule cites a `DDD-` rule, that principle
belongs to `ddd-architect`: apply its catalogue for it, never restate it here.

When the tailoring says `domain_model: no` (CRUD code: no entity or aggregate guards its invariants, even when
business rules are scattered in controllers and services), give no DDD advice: no aggregates,
value objects, typed ids or outbox. The `CA-` rules still apply, in their non-DDD form: a decision goes to one domain-level function or class, not to an
aggregate.

## 3. Design and implementation in an existing codebase

Apply the rules in the forms the tailoring and the code choose. For each pattern the work touches, read its file
through the index [references/patterns/README.md](references/patterns/README.md): the contract any implementation must meet, a minimal shape, the
choices left to the project. When the project has a reference file for the pattern, read the code at its
`reference`, follow it and cite it as `path:line`. When it has none and the work uses a mechanism that implements
a card well (a unit of work, a pipeline behaviour, a port), propose its reference file as a diff, applied on the
user's yes; when the file exists, change only the fields of the template and keep every other field.

Existing code is the strongest pull on new code: a feature written next to a handler that opens its own
transaction, checks permissions inline and switches on a type will do the same, and say nothing. So, for each
house pattern you meet that breaks a rule:

- **The right mechanism exists** (a unit of work, a pipeline behaviour, a port): use it, even if the nearest
  handler does not.
- **It is missing but local** (a port for a new external call, a method on the aggregate for a new rule, one
  owner for a variation by type): add it as part of the feature.
- **It is missing and cross-cutting** (no pipeline at all, no unit of work): do not build infrastructure
  unasked. Keep the concern out of the use-case code as far as the code allows, and report the gap.
- **Never add another copy** of a `switch` on a type, a predicate, or a rule the domain already checks.

Before you finish, check the new code against CA-A1, CA-A2, CA-A3, CA-A4, CA-D2 and CA-P2, fix what fails and
check again: these are the rules new code breaks most when it imitates its neighbours.

End the reply with this section, labels in English, content in the tailoring's language, paths relative to the
repository root and a `DDD-` ID where the pattern belongs to that catalogue, even when it is empty ("none met"):

```markdown
## House patterns met

| Pattern met | Where | What I did | Suggested improvement |
|---|---|---|---|
| {handlers save by themselves} | {src/Lending/ReturnBook.cs:31} | {used IUnitOfWork in the new handler} | {move ReturnBook and 3 others to the unit of work (CA-A1)} |
```

When the user explicitly asks for a design that breaks a rule, the decision is theirs: name the rule and its cost
once, build what they asked, and write the waiver as an ADR with the `adr` skill, with the rule in `realizes`,
proposed until they say who accepted it. A waiver on record is reported as waived by every later review; one left
in a chat message comes back as a finding.

## 4. Review

Hand the review to the `clean-architecture-reviewer` agent with: the paths or modules to review, the tailoring
file's path when there is one, the ADR folder, and the absolute path of this skill's folder. Do not add your own
assessment: the agent's value is a reading that is not anchored on yours. It returns a report in the shape of
[assets/review-report.md](assets/review-report.md). Give the user that report as it is, headings and table
included, without translating them: reworded or regrouped, two reviews of the same code can no longer be
compared. Your own remarks, if any, go after it, below a horizontal rule.

When the code has a domain model (`domain_model: yes`), offer the `ddd-reviewer` review as well; for a general
architecture review of such code, run both reviewers in parallel and give the two reports one after the other,
each in its own shape. With `domain_model: no`, run this reviewer only: a DDD review there prescribes
aggregates and an outbox to code that needs neither.

## 5. Decisions

A design or a review ends with the decisions it needs (Decisions needed in the report). List them and offer to
record each one with the `adr` skill. The ADR is proposed until the user says who accepted it; this skill never
marks a decision accepted.

## Example

A library's loan service adds "renew a loan". The neighbouring `ReturnBook` handler opens a transaction, logs
rejections inline and computes the fee with a `switch` on the member tier. Under this skill the new
`RenewLoan` handler goes through `IUnitOfWork`, the renewal limit becomes `Loan.Renew(policy, today)`, the fee
moves to the `MemberTier` owner that `ReturnBook` can later use, and *House patterns met* lists the transaction,
the inline logging and the duplicated `switch`, each with its rule and the next step.
