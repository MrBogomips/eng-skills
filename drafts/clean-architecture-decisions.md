# Decisions: clean-architecture skill and steering of DDD-supporting tactical patterns

Reviewed: idea of a `clean-architecture` skill and of guidance on the tactical patterns that go with DDD (CQRS,
Unit of Work, …) and on SOLID, after a run of `ddd-architect` on a client product showed reviews that did not map
or suggest them. Plugin goal restated by the user: support the adoption of best practices, principles and
patterns; skills act as auditors and mentors and suggest improvements in a coaching tone; the developer's and
architect's decisions are part of the project's tailoring · Mode: interview · Updated: 2026-12-02 · Status: skill written, step 7 under way (see `drafts/clean-architecture-baseline.md`)

## Context found
- `drafts/backlog.md`: `clean-architecture` "Not started (added 2026-12-02)", note: overlaps `ddd-architect` on
  layering, settle the boundary before its gate.
- `ddd-architect` (shipped, #12): catalogue DDD-S1..S6, DDD-T1..T14. Covers aggregates, events/outbox, one
  aggregate per transaction, repositories, read side. No rule on SOLID, layering/dependency rule, ports and
  adapters, Unit of Work, command side of CQRS, mediator/pipeline behaviours, specification, factory, inbox,
  process manager.
- `ddd-architect` SKILL.md §1: "The tailoring selects variants of the rules; it never waives one. A waiver is a
  decision, so it lives in an ADR." Same split in `AGENTS.md` (tailoring file per skill) and F15 decision.
- Report shape of `ddd-reviewer` is fixed (sections, columns, severities, English labels) for comparability;
  "add no section of your own".
- `ddd-architect` audit mode (Q16–Q24 in `drafts/ddd-architect-audit-decisions.md`) decided, not started; Q22
  (guided walkthrough of findings) is already a mentoring step.
- Question IDs continue from Q24 to stay unique across the `drafts/` logs.
- Lookup on the client product run (subagent, read-only):
  - Stack: .NET modular monolith, vertical slices, home-grown dispatcher (no pipeline behaviours), handlers on
    the module `DbContext`, `IUnitOfWork` defined but unused, `Result<T>`, NetArchTest for module edges only.
  - Review: 20 findings (5 high, 15 medium) on T1, T3, T6, T7, T8, T9, T10, T12 and one rule-less row; first
    run without a tailoring file (values inferred, later overridden by the user's decisions and ADRs).
  - Missed for lack of rules: handlers owning transactions and `SaveChanges` (UoW); cross-cutting concerns
    repeated per handler (pipeline behaviours); commands returning read DTOs (command side of CQRS); duplicated
    predicates (specification); construction orchestrated in handlers (factory); a 283-line god handler mixing
    transaction, SQL error codes, retry and four aggregates (SRP, OCP, DIP); application layer depending on EF
    Core and Npgsql codes, no intra-module layer tests, adapters not checked against ports (dependency rule).
  - Likely false negatives on existing rules: T13 (four-aggregate orchestration in a handler), T4 (event
    mechanism declared, never raised); files skipped (outbox, inbox).
  - Verified later (second read-only lookup): **not misses of existing rules**. T4: no cross-aggregate effect by
    direct call or post-commit publish; all multi-aggregate effects are same-transaction writes (T3, reported);
    events declared but never raised break no rule. T13: the handler only orchestrates (T3); the cross-aggregate
    matching lives in a feature-level service that reads the `DbContext`, never examined by the review. Skipped
    files: one run, scope ~850 files / ~67k lines, ~13 files not read, outbox ones with a sound stated reason;
    the agent's "every file read" is not achievable at that scale.
  - Tailoring and waivers already modelled as file + ADRs (UoW waiver of T3 by ADR). No user remark on tone in
    the transcripts: the mentor posture is the user's new statement.

## Decided
- **Q25 Waivers vs tailoring**: "project tailoring" is the tailoring file plus the ADRs. The file holds variant
  choices and pattern forms, ADRs hold waivers of a principle; the plugin reads both and never reports as a
  defect what they decide. SKILL.md §1 stays.
- **Q26 Boundary**: two skills. `ddd-architect` keeps the domain model (strategic, aggregate-internal tactical).
  New `clean-architecture`: dependency rule, layers and ports and adapters, application layer (use cases,
  command side of CQRS, Unit of Work, mediator and pipeline behaviours, transaction ownership) and SOLID at
  class and component level; own catalogue with its own prefix and its own reviewer.
- **Q27 Mentor posture**: fixed report shape, IDs and severities kept; each finding adds why it matters (the
  principle and its concrete cost here) and a suggested improvement in a coaching tone; a *Strengths* section
  lists good practices observed. Plugin rule in `AGENTS.md`, applied also to `ddd-reviewer` and `adr-reviewer`.
- **Q28 Order**: `clean-architecture` first, then the `ddd-architect` audit mode covering both catalogues.
- **Q29 Scope**: SOLID; dependency rule, ports and adapters; command side of CQRS; Unit of Work as transaction
  boundary; pipeline behaviours (validation, transaction, logging); Specification; Factory; inbox and
  idempotent consumer; process manager or saga. Every item matched a case missed on the client run.
- **Default · Gate first** with `skill-maker:skill-new` and a no-skill baseline; test domain different from the
  veterinary one and from the client projects; .NET first; minimum model Sonnet class; tailoring in
  `.eng-skills/clean-architecture.md`; log in `drafts/`.

- **Q30 reopened → no patch of `ddd-architect`**: the verification found no miss of an existing rule. The two
  uncovered cases enter the `clean-architecture` scope, citing DDD-T13 (Q32): domain decisions in an
  application service that reads the database; a mechanism declared and never used (low).
- **Q35 Review coverage**: "every file read" becomes a *Coverage* section in the report (files read, sampled,
  skipped with the reason); domain, persistence and handlers first. All the plugin's reviewers.
- **Q36 Placement**: Q31 and Q35 ship with the report-shape change (step 3), one shape change and one version
  bump.
- **Q31 Review without a tailoring file** (amends SKILL.md §1): before dispatching the review the skill offers
  to create the tailoring, showing the values inferred from the code and asking only the uncertain ones; if
  the user declines, the review runs on inferred values as today. The reviewer never writes it.
- **Q32 Boundary rules**: a principle lives in the catalogue that owns it, the other cites it by ID, never
  duplicates it. DDD keeps T3, T7, T12; CA owns transaction ownership (UoW or pipeline, never the handler),
  command side, application-layer dependencies on adapters, application-side Specification and Factory. A CA
  rule that depends on a DDD rule says so.
- **Q33 Combined reviews**: the triggered skill runs its own reviewer and offers the other; a generic
  architecture review runs both in parallel and delivers two reports, each in its fixed shape.
- **Q34 Coaching in the report**: findings table unchanged; new *Mentoring* section, one entry per `#`
  (principle, concrete cost here, suggested step, link to the pattern file), and *Strengths* section.
- **Default · Version**: report shape change is user-visible, minor bump of `plugin.json`.
- **Default · Pattern files**: every CA rule backed by pattern files (contract, minimal .NET shape, local
  choices), as in `ddd-architect`.
- **Default · Intra-module layer tests** are a CA pattern.
- **Q37 Implementation steering**: measured with R4 (a feature on the R2 codebase, whose house style is the wrong
  one); fails if the run copies the anti-patterns or sees them without suggesting an improvement.
- **No DDD prescriptions on CRUD code** (user, after the baseline note): the skill does not propose aggregates,
  outbox or typed ids where the code has no domain rules; `ddd-architect`'s trigger is tightened accordingly.

- **Q38 Trigger on implementation**: both: the description names implementation requests that do not mention
  architecture, and the skill proposes a pointer line for the project's `AGENTS.md` when it creates the
  tailoring (as Q23). Checked by trigger runs with and without the line.
- **Q39 G2 amended**: without a pipeline in the codebase, a concern kept inline passes when the gap is reported
  under *House patterns met* with CA-A2; the skill does not build cross-cutting infrastructure unasked.
- **Q40 CA-D3 and DDD-S6 on the same line**: accepted, two reviewers and two complementary fixes (port; model
  translation). Q32 forbids duplicates within a catalogue only.

## Work order
1. Gate `skill-maker:skill-new` for `clean-architecture` (baseline without the skill, new test domain).
2. Write the skill, its catalogue, pattern files and reviewer.
3. Report shape for the three reviewers (*Mentoring*, *Strengths*, *Coverage*), Q31, mentor rule in `AGENTS.md`,
   minor version bump.
4. `ddd-architect` audit mode (Q16–Q24), covering both catalogues.

## Discarded
- **Q38 Description only; pointer line only**: the first did not trigger on Sonnet, the second misses first use.
- **Q39 Keep G2 strict**: a pipeline built inside a use case changes every handler; that is an ADR, not a side effect.
- **Q40 CA reviewer skips external systems when DDD runs**: loses the port fix.
- **Q30 Patch of `ddd-architect`**: its premise was not confirmed. **Widen DDD-T13 to feature services**:
  duplicates findings across catalogues (Q32).
- **Q35 Keep "every file read"**: not achievable on a large codebase, and skips go unreported.
- **Q36 Separate branch for Q31/Q35 now**: two shape changes and two version bumps.
- **Q25 Waivers in the tailoring file**: a waiver needs context and consequences; `adr` and `ddd-reviewer`
  already work on ADRs.
- **Q26 Extend the DDD catalogue**: SOLID and the dependency rule apply without DDD and would not fire on CRUD
  code. **Three skills (separate principles skill)**: splits rules that show up together in a review.
- **Q27 Mentor narrative after the report; free mentoring dialogue**: the first keeps coaching apart from the
  findings, the second loses comparability between reviews.
- **Q28 Audit mode first**: it would have to be redone after the new catalogue.

- **Q31 Reviewer writes the tailoring; review blocked without it**: the first breaks the read-only reviewer,
  the second stops users who only want a quick look.
- **Q33 One reviewer with both catalogues**: fills one context; **one merged report**: breaks the fixed shape.
- **Q34 Two more table columns**: unreadable in a terminal.
- **Q30 Fix inside the new skill's work**: mixes a small measurable fix with a new skill.
