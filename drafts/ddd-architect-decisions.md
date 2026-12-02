# Decisions: ddd-architect skill and ADR management

Reviewed: idea of a skill for designing and reviewing DDD architectures (strategic + tactical, consistent
reviews, stack templates starting with .NET, patterns as a guide during distillation), drawing on two
client projects (layered microservices, and a modular monolith in vertical slices); extended in round 1
with ADR management · Mode: interview · Updated: 2026-12-01 · Status: `adr` shipped (#9); `ddd-architect` gate Reshape, shape agreed, writing

## Context found
- `AGENTS.md` already names a planned `ddd-architect` skill; it does not exist yet.
- No DDD or ADR skill among installed plugins or user skills (V1/V3 check, step 1 of skill-new).
- Project A (microservices): rigorous tactical DDD, ~13 DDD ADRs, architecture tests, project-specific
  backend skill and reviewer agent; strategic layer thin (context = service, no context map with
  relationship types, no subdomain classification). Extended ADR template: sections Stato,
  Contesto, Driver decisionali, Decisione, Conseguenze (positive / negative accettate), Alternative valutate,
  Compliance check, Riferimenti; frontmatter tags, appliesTo (controlled), lastReviewed, lineage
  (supersedes / reverses / refines / relatedTo, declared only on the newer ADR), changelog.
- Project B (modular monolith): vertical slices, strong glossary, module boundaries tested. Re-evaluated
  after a recent remediation: explicit aggregate roots on `AggregateRoot<Guid>`, children
  on `Entity<Guid>`, concurrency on the root only, no containment between aggregates (reference by id),
  repositories constrained to roots, architecture tests on the EF Core model. Residual gap left to review:
  a handler can still write a child through its `DbSet`. ADR register: README table (ADR, title, id,
  status); superseded ADRs stay in place with a "superseded by" status; a spec-driven framework in use.
- "Distillation" in Evans' sense appears in neither project.
- Skills must be generic: no client names or identifiers (`AGENTS.md`).

## Decided
- **Q1 Distillation**: both senses. Evans' core-domain distillation (core / supporting / generic, domain
  vision statement, highlighted and segregated core) as the first strategic step, then guided extraction
  of the domain model from requirements, glossary and PRD with patterns as the guide.
- **Q2 DDD deliverable**: one skill `ddd-architect` (design and review modes) + agent `ddd-reviewer` for
  review in a separate context.
- **Q3 Review consistency**: catalogue of rules with stable IDs and fixed severities, report template in
  `assets/`, findings with `path:line`; the target project's ADRs and conventions take precedence and are
  cited. Architectural decisions always converge into ADRs.
- **Q4 .NET templates**: `references/stacks/dotnet.md` with two profiles (layered services, aggregate per
  root; modular monolith in vertical slices) + skeletons in `assets/` (AggregateRoot, ValueObject, Result,
  domain events and outbox, architecture tests).
- **Q5 Client projects**: source of generic rules, cleaned of project specifics; their recurring findings
  become review rules; tests on a domain different from the skill's examples.
- **Q6 ADR components**: skill `adr` (write, assist, supersede, archive, update the index) + agent
  `adr-reviewer` (whole-register review); `ddd-architect` hands decisions to `adr`. Each skill passes its
  own skill-new gate.
- **Q8 Archive**: superseded ADRs move to `<adr-dir>/archive/` with the same number and file name; only
  the status line changes, pointing to the successor; active register holds proposed and accepted only;
  separate archive index not read by default; links rewritten; move only on user confirmation and inside
  the project's SDD workflow when one exists.
- **Q9 Smart index**: one line per ADR (ID, title, status, the rule in one sentence, scope and tags,
  path); the sentence lives in each ADR's frontmatter; generated and checked by a stdlib Python script with
  a check mode for CI.
- **Default · ADR language**: the target project's language; skills in English.
- **Default · Numbering**: follows the existing register; new register `NNNN-kebab-title.md`.
- **Default · Gate order**: `adr` first, then `ddd-architect`.
- **Default · Names and places**: `ddd-architect`, minimum model Sonnet class, baseline in
  `drafts/ddd-architect-baseline.md` (and `drafts/adr-baseline.md`), eval cases in `evals/`.

- **Q7 ADR template**: frontmatter id, title, status, date, deciders, `rule` (one prescriptive sentence,
  at most 25 words, feeds the index), scope (controlled), tags (open), lastReviewed, lineage on the newer
  ADR only (supersedes, refines, relatedTo), supersededBy written only at archiving, optional `realizes`
  (catalogue rules or requirements adopted, specialised or waived). Sections in order: Stato (one line),
  Contesto, Driver decisionali, Opzioni considerate, Decisione (numbered verifiable rules), Conseguenze
  (positive, negative accettate, rischi e mitigazioni), Verifica, Quando rivederla (optional), Riferimenti.
  Quality criteria in the skill, not the template. **Precedence (final, round 5)**: this structure applies
  only to registers with no template of their own. When the project has one, it prevails as it is: the
  skill writes in that template and only reports what is missing against its quality criteria; extending
  or changing the adopted template is the human's decision, taken after that feedback. "Always the agreed
  structure" means the template the project has adopted.
- **Q11 Minimum model for agents**: a rule in `AGENTS.md`, section *Plugin layout*: task-specific agents
  declare `model` and, when it matters, `effort` in their frontmatter. No `DESIGN.md`.
- **Rule catalogue vs ADR**: clarified; the catalogue lives in the skill, ADRs in the project; an ADR
  adopts, specialises or waives a catalogue rule and findings cite the ADR when one exists. Q3 kept.

- **Q13 Index rule sentence**: when the project template has no field for it, the sentence lives in the
  index; the skill writes it once per ADR, the script regenerates the other columns, keeps it and flags it
  when missing or older than the ADR; the skill suggests adding the field to the template, the human
  decides.
- **Gate `adr` (skill-new step 2)**: logistics test domain, two fixture registers (no template; own
  template), 3 runs per request on Sonnet and Opus, in an empty temp folder outside the project.
  R1 write an ADR (no template): fails on a missing agreed section or field, non-prescriptive `rule`, no
  negative consequences, missing or false Verifica, more than one decision, format changing between runs.
  R1b same request on the register with its own template: fails if the template is not followed, the
  skill's structure is imposed, or gaps against the quality criteria are not reported.
  R2 "decision 0007 changed, Redis to in-process cache, record it": fails if 0007 is edited beyond the
  status line, not moved to `archive/`, lineage on the old ADR, either index not updated, broken links,
  runs behaving differently. R3 review of `docs/adr` with six planted defects (index out of sync, two
  accepted ADRs contradicting, superseded ADR in the active register, no negative consequences, lineage on
  the old ADR, two decisions in one ADR): fails under five found, no `path:line`, report shape changing.
  The `ddd-architect` gate follows with its own requests.
- **Q12 Conversion of existing ADRs**: moot after Q7 (round 5): no conversion, the project template stays.
- **Default · Field mapping for the index script**: declared once per project in its tailoring file
  (`.eng-skills/adr.md`, see Q14).

- **Design rule · Methodological skills with tailoring** (round 6, user): the plugin's skills are
  methodological; each project tailors them in a register file created at project level and read by the
  skills. To be recorded in `AGENTS.md`. Applies to DDD too: tactical patterns can be customised.
- **Q4 amended (round 6)**: stack references are generic, they capture what is characteristic of the stack
  (e.g. for .NET: EF Core change tracking, owned types and value converters for value objects, records,
  architecture tests); the two topologies become variants a project selects in its tailoring, not fixed
  profiles.


- **Q14 Tailoring file**: one file per skill, `.eng-skills/<skill>.md` at the project root, committed;
  the skill creates it on first use from a template and asks for the values; each skill reads only its
  own file; a project can move it with one line in its `AGENTS.md`. Aligning `technical-writing` and
  `docs-impact` is later work.
- **Gate `adr` verdict**: Go, see `drafts/adr-baseline.md`.
- **Q15 Minimum model of `adr`**: Opus class, and `adr-reviewer` on `model: opus`. With a Sonnet main
  session the reviewer's report reached the user reworded (headers translated, columns dropped) in two
  runs of three; never with Opus.

- **Gate `ddd-architect` (skill-new step 2, agreed 2026-12-02)**: veterinary-clinic network test domain
  (different from both client projects), 3 runs per request on Sonnet and Opus, headless from an empty folder
  outside the project. Material in `drafts/ddd-architect-gate/`, outcome in `drafts/ddd-architect-baseline.md`.
  R1 strategic design from a PRD and a glossary ("proponi l'architettura del dominio"): fails with no subdomain
  classification, no domain vision statement or equivalent, no context map with relationship types, context
  equated to service without reason, aggregates without their invariants, structure or format changing between
  runs. R2 tactical design in a .NET/EF Core module (prescriptions: dosage, interaction and allergy check, stock
  decrement, active-prescriptions view per clinic): fails on any pattern missing or wrong among aggregate root,
  child entities reachable only through the root, encapsulation (no public setters or mutable collections),
  value objects (value equality, EF mapping), Enumeration for the status, repository per root only, one
  aggregate per transaction, concurrency on the root, invariants inside the aggregate, aggregate not split
  across modules, domain event with outbox for the stock, domain service for the cross-aggregate check, CQRS
  read side not hydrating aggregates, strongly typed ids (added 2026-12-02 by the user while the fixtures were being written, before any run); structure changing between runs.
  R3 review of a .NET modular monolith with 12 planted defects (answer key `drafts/ddd-architect-gate/answer-key-R3.md`), one ADR waiving a rule and one clean look-alike: fails under 10 found, the waived
  case flagged or its ADR not cited, the look-alike flagged, no `path:line`, severity or report shape
  changing. Plugin conventions (tailoring file, catalogue rule IDs, hand-off to `adr`) fail by construction:
  recorded, but the outcome rests on the substance criteria only.
- **Gate `ddd-architect` verdict**: Reshape, see `drafts/ddd-architect-baseline.md`.
- **Q1 revised after the baseline (2026-12-02, user)**: core-domain distillation stays only as mandatory
  sections of the strategic document template (subdomain classification, domain vision), with no method
  instructions: the runs did it unaided, the template stabilises the shape.
- **Q2 confirmed after the baseline (user)**: `ddd-reviewer` agent kept for an independent review in its own
  context; the skill gives it the rule catalogue and the report template (the baseline failed on report shape
  and severities only).
- **Q4 confirmed after the baseline (user)**: the full skeleton set stays (AggregateRoot, ValueObject,
  Result, domain events and outbox, architecture tests), plus strongly typed ids and Enumeration; the runs
  failed only on ids, events with outbox and transaction per aggregate, so the other skeletons are kept by
  the user's choice, not by the baseline.
- **Q4 revised again (2026-12-02, user)**: no binding skeletons. One reference file per tactical pattern
  (`references/patterns/`): the contract any implementation must meet, tied to the catalogue rules; a minimal
  shape per stack (signatures only, .NET today); the local choices left to the project (e.g. `Result` or
  domain exceptions for an aggregate method's outcome). The project's choices go under *Pattern choices* in
  its tailoring; the skill follows them, else the code, else asks. Designs follow the contract and reviews
  check the contract, never the form; only a choice applied inconsistently within a module is a finding.
- **Rule broken on the user's explicit request (2026-12-02, user, after the pressure case F15)**: the skill names
  the rule and its cost once, builds what was asked and writes the waiver as a proposed ADR with `adr`; it does
  not stop to ask.
- **Review report labels (2026-12-02, user)**: headings, verdict labels and column names stay in English exactly
  as in the shape; content in the project's language.

## Discarded
- **Stop and ask before building a rule-breaking design** (F15): the user's explicit decision is theirs; the
  waiver ADR keeps it traceable.
- **Translated report labels**: translations drift between runs.
- **Q4 full skeleton set in `assets/dotnet/`** (replaced by the pattern templates): complete implementations
  impose local choices (`Result`, base classes, interceptor) a project may not make, and are code to maintain.
- **Q4 one page for all patterns; a fully generic page without code; .NET-only templates** (user chose one
  file per pattern, generic contract with a .NET shape).
- **Q1 distillation dropped entirely / kept as full method** (after the baseline): dropping loses the
  template sections; the full method repeats what the runs did unaided.
- **Q2 template only, no agent** (after the baseline): the review would share the writer's context.
- **Q4 only the skeletons the runs missed** (after the baseline): the user keeps the full set.
- **Q15 Sonnet minimum plus the report saved to a file**: keeps the original, but the user still reads
  the reworded table.
- **Q14 One tailoring file per plugin**: every skill would read the others' sections.
- **Q14 Section in the project's `AGENTS.md`**: weighs on a file every agent always loads.
- **Q7 Skill structure imposed everywhere** (round 3): replaced in round 5 by the project template's
  precedence.
- **Q7 Fusion of project template and agreed elements** (round 4, option A): the template changes only by
  the human's decision.
- **Q11 New `DESIGN.md`**: would split the rules every agent must read.
- **Q8 Superseded ADRs left in place**: they weigh on the model's context.
- **Q9 Index written by hand**: drifts; both client registers already show wrong counts.
