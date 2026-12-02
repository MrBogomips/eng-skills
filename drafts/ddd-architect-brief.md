# Brief: ddd-architect skill and ddd-reviewer agent

## 1. Task and who starts it

The `ddd-architect` skill designs and reviews domain-driven architectures: the strategic design of a system
from its requirements, the tactical design of a module, and the review of an existing codebase against DDD
rules. The model picks it on its own when a domain model, bounded contexts or aggregates are to be designed
or reviewed; the review runs in the `ddd-reviewer` agent, in its own context, and every decision taken goes
to the `adr` skill.

## 2. What the skill holds (one line per failure seen, `drafts/ddd-architect-baseline.md`)

1. Strategic document in one fixed shape (`assets/strategic-design.md`), with sections: subdomains
   (core, supporting, generic) and domain vision statement (Q1: template only, no method text), bounded
   contexts, context map, aggregates, decisions to record. (Failures 3, and Q1.)
2. Context map: every relationship between two contexts names its type from a fixed vocabulary (partnership,
   shared kernel, customer/supplier, conformist, anticorruption layer, open host service, published
   language, separate ways) and its upstream side. (Failure 1.)
3. Aggregates: each one lists the invariants it protects, one per line, and what it references by id.
   (Failure 2.)
4. Tactical rules the runs missed, as rules of the catalogue (`references/rules.md`): strongly typed ids;
   an effect on another aggregate travels as a domain event through an outbox, never as a direct call; one
   aggregate per transaction, never a transaction shared across modules. (Failures 4, 5, 6.)
5. The rule catalogue: stable IDs, fixed severity, one line each, covering the review checks too (child
   written outside its root, containment between aggregates, concurrency on a child, repository for a
   non-root, mutable value object, public setters or mutable collections, status logic outside an
   Enumeration, read side hydrating aggregates, aggregate split across modules). The runs found these
   defects unaided: the catalogue exists for the IDs and severities of a stable report, so each entry is a
   rule and its severity, not an explanation. A project ADR adopts, specialises or waives a rule, and the
   finding cites the ADR. (Failure 7, and Q3.)
6. Review: handed to the `ddd-reviewer` agent with the catalogue and the report template
   (`assets/review-report.md`): fixed sections and columns, severity from the catalogue, `path:line` on
   every finding, ADRs cited. (Failure 7, and Q2.)

Plus, from the decisions (not from a baseline failure, decided by the user):

- Tailoring in `.eng-skills/ddd-architect.md` (AGENTS.md rule), created on first use from
  `assets/tailoring.md`: stack, topology variant (layered services with one aggregate per root, or a
  modular monolith in vertical slices), pattern choices (id type, Enumeration or enum, repository or
  `DbContext`), ADR hand-off.
- .NET stack reference `references/stacks/dotnet.md`: what is characteristic of the stack (EF Core change
  tracking, owned types and value converters, row version on the root, records for value objects, outbox
  through a `SaveChanges` interceptor, architecture tests); topologies as variants the tailoring selects
  (Q4 amended).
- .NET skeletons in `assets/dotnet/`: AggregateRoot and Entity, ValueObject, StronglyTypedId with its EF
  converter, Enumeration, Result, DomainEvent and Outbox, ArchitectureTests (Q4, full set by user choice).
- Hand-off of decisions to the `adr` skill (Q6).

Everything else the model already does: leave it out (bounded contexts from glossary ambiguities, core from
the PRD, choosing a modular monolith from constraints, aggregate roots with owned children, encapsulation,
concurrency on the root, cross-aggregate checks outside the aggregate, finding the defects themselves,
honouring a waiving ADR).

## 3. Test cases

R1, R2 (two turns), R3 in `drafts/ddd-architect-gate/prompts.md`, fixtures and answer key in
`drafts/ddd-architect-gate/`, criteria in `drafts/ddd-architect-decisions.md` (Gate `ddd-architect`). The
with-skill runs use `run.sh` with `--plugin-dir <repo>`; they end in `evals/` as cases at the close.

## 4. Constraints

- Frontmatter: `name: ddd-architect`, `description` (third person; what it does, when to use, what it is not
  for: not for ADR writing, which is `adr`, nor for diagrams alone; 100-200 words, under 1024 characters),
  `metadata.minimum-model: Sonnet class or above`. No `version`.
- English (public skill); documents in the target project's language.
- Body under 500 lines, as short as the list allows; reasons instead of capitals; at most one example, from
  an event-ticketing domain (not veterinary, not logistics, not the client domains).
- Generic: no project or client names.
- Scripts: none.
- Agent `ddd-reviewer`: a contract (role, inputs, output format, done when); read-only tools (Read, Grep,
  Glob); `model: sonnet` to start, revisited in step 7 (the `adr-reviewer` needed Opus because a Sonnet main
  session reworded its report).
- Test material outside the skill folder (T7): evals in `evals/`.

## 5. Where it goes

`skills/ddd-architect/`, `agents/ddd-reviewer.md`; README per skill; plugin version raised (DoD).
