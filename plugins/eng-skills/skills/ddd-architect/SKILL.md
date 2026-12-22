---
name: ddd-architect
description: Designs and reviews domain-driven architectures. Use when a domain model is to be designed from requirements, a PRD or a glossary (subdomains, bounded contexts, context map, aggregate design), when a system is to be split into modules, a modular monolith or microservices along domain boundaries, when a feature is to be designed or implemented as aggregates, entities, value objects, domain events, domain services and CQRS read models, including with EF Core, when a codebase's DDD patterns are to be audited as the reference for new code, or when an existing codebase or its domain layer is to be reviewed for DDD problems (aggregate boundaries, transactions, encapsulation, events, read side, persistence in the domain). On first use it creates a per-project tailoring file, `.eng-skills/ddd-architect.md`. Not for writing ADRs themselves (adr), drawing diagrams alone, application-layer, layering or SOLID review (clean-architecture), or any review or design of CRUD code where no entity guards its own invariants.
metadata:
  minimum-model: Sonnet class or above
---

# DDD architect

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

This skill does not teach domain-driven design: the model knows it. It fixes what unaided designs and
reviews leave out or change from run to run: relationships in the context map without a pattern, aggregates
without their invariants, primitive ids, effects on other aggregates made by direct calls or in a shared
transaction, a read side that loads aggregates, and a report whose shape and severities change every time.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the
target project's root.

## 1. Tailoring

Read `.eng-skills/ddd-architect.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. If there is
none, create `.eng-skills/ddd-architect.md` from [assets/tailoring.md](assets/tailoring.md), filling what the
repository shows: the stack, the topology (one deployable with module folders, or one service per context), the
module paths, and the choices the code already makes (id types, statuses, repositories or `DbContext`, read
side). Ask the user only for what the repository does not show, and tell them the file was created. An audit
never creates it: it proposes it in its report (section 7). Before a review with no tailoring, offer to create
it the same way: show the inferred values and ask about the uncertain ones; if the user declines, the review
runs on inferred values and says so. The reviewer never writes the file.

The values are the keys of the file's YAML front matter; keep the keys you do not know, and the Pattern choices and
notes in the body. A file in the earlier form, with the values in a fenced `ddd-config` block, is rewritten when the
skill designs or writes: those keys go to the front matter, every value and comment kept and the body left as it
is, and the user is told; `modules` becomes a mapping, one `name: path` line each. A review or an audit leaves the
file as it is, reads the earlier form, and offers the migration at the end.

Pattern references live in the folder `pattern_refs` names (default `docs/patterns`): one file per adopted
pattern, in the shape of [assets/pattern-reference.md](assets/pattern-reference.md). Before a review or a design,
for each file whose `pattern` is a card of this skill, run `git diff --stat <its commit> -- <its reference
path>`. A reference that changed is a project template that changed: say so and ask the user to look at it
carefully before going on; offer to run the audit again.

A tailoring with an `## Evidence` section comes from an older version of this skill. Propose, as one diff applied
on the user's yes, one reference file per line of it (pattern ID from the card index, its rules, the line's
`path:line`, the section's commit, the variant from the tailoring), the `pattern_refs` key, and the removal of
the section.

The tailoring selects variants of the rules; it never waives one. A waiver is a decision, so it lives in an
ADR.

## 2. Read the rules and the project's decisions

Read [references/rules.md](references/rules.md), the project's ADRs (`adr_dir` in the tailoring) and, when
the tailoring names a stack with a reference in [references/stacks/](references/stacks/), that reference.
An accepted ADR whose `realizes` lists a rule governs that rule in this project: it adopts, specialises or
waives it. A proposed ADR governs nothing yet.

## 3. Strategic design

From requirements, a PRD, a glossary or interviews: write the document in the shape of
[assets/strategic-design.md](assets/strategic-design.md), every section in order, in the tailoring's
language. Keep the shape even for a short answer: designs of the same system stay comparable only if they
are laid out the same way.

- Context map (DDD-S1): one row per relationship, with its pattern and its upstream side. An edge drawn
  without a pattern hides the decision that matters most when the two teams or modules disagree.
- Aggregates (DDD-S2): under each one, the invariants it enforces in every transaction. They are what fixes
  the aggregate's boundary: a name with no invariants is a guess at a boundary.
- Write the document where the project keeps working documents; when none is recorded, give it in the reply
  and ask where to save it.

## 4. Tactical design and implementation

Apply the tactical rules to the module's code, in the stack reference's terms, with the forms the tailoring
chooses. Three are the ones unaided
implementations miss, so check each one before you finish:

- **Strongly typed ids (DDD-T11)**, unless the tailoring says `ids: primitive`: one id type per aggregate
  with its persistence converter. A swapped pair of `Guid` arguments compiles and corrupts data silently.
- **Effects on other aggregates (DDD-T4)**: raise a domain event, store it in the outbox in the same
  transaction, and let a handler change the other aggregate. A direct call or a publish after the commit
  loses the effect on a crash, or couples the two modules.
- **One aggregate per transaction (DDD-T3)**: no transaction shared across aggregates or modules, even on the
  same database.

When the user explicitly asks for a design that breaks a rule (one transaction "because the tech lead decided",
no outbox "for the demo"), the decision is theirs: name the rule and its cost once, build what they asked, and
write the waiver as an ADR with the `adr` skill, with the rule in `realizes`, proposed until they say who
accepted it. A waiver on record is
reported as waived by every later review; one left in a chat message comes back as a defect.

For each pattern the design touches, read its file in [references/patterns/](references/patterns/): it gives
the contract every implementation must meet, a minimal shape and the choices left to the project. The form
follows the project's *Pattern choices* in the tailoring (`Result` or exceptions, base classes or
conventions, and so on). When a choice is not recorded, follow what the code already does; when the code
does not show it either, ask, then record the answer in the tailoring. When the project has a reference file
for the pattern, read the code at its `reference`, follow it as the project's template and cite it as
`path:line`. The templates are never a form to impose: two projects can meet the same contract in different ways.

## 5. Review

Hand the review to the `ddd-reviewer` agent with: the paths or modules to review, the tailoring file's path
when there is one, the ADR folder, and the absolute path of this skill's folder (the agent reads the rules, the
report shape and the references from it). Do not add your own assessment: the agent's value is a reading that is
not anchored on yours. It returns a report in the shape of [assets/review-report.md](assets/review-report.md).
Give the user that report as it is, table and English headings included, without translating them: reworded or regrouped, two reviews of the same code can no
longer be compared. Your own remarks, if any, go after it, below a horizontal rule, never as a section of the
report.

## 6. Decisions

A design or a review ends with the decisions it takes or needs (section 6 of the strategic document, Decisions
needed in the report). List them and offer to record each one with the `adr` skill. The ADR is proposed until
the user says who accepted it; this skill never marks a decision accepted.

## 7. Audit

When the user asks how the project implements DDD, or for its patterns as a reference for new code, hand the
audit to the `ddd-reviewer` agent in `audit` mode, with the same inputs as a review and the current commit
(`git rev-parse --short HEAD`). Write nothing before the report, the tailoring included. The audit describes; it never judges: a review does that. It returns a report in
the shape of [assets/audit-report.md](assets/audit-report.md): give it as it is. Then ask, in one question,
which proposed diffs (tailoring, pattern reference files, `AGENTS.md`, project skills and agents) to apply, and
apply only those. When you write a reference file that exists, change only the fields of
[assets/pattern-reference.md](assets/pattern-reference.md) and keep every other field and the body.

## Example

A ticketing platform reserves seats and takes payments. A design that ends "Payment confirms the order" has an
edge without a pattern and an effect without a carrier. Under this skill the context map row reads `Payments →
Ordering · customer/supplier · PaymentCaptured event`; `TicketOrder` lists "a paid order holds exactly the
seats it reserved" as an invariant; capturing a payment changes only `Payment`, raises `PaymentCaptured` into
the outbox, and an Ordering handler marks the order paid in its own transaction.
