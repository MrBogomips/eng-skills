# Brief: clean-architecture skill and clean-architecture-reviewer agent

## 1. Task and who starts it

The `clean-architecture` skill reviews and steers the structure around a domain model: dependency rule, ports and
adapters, the application layer (transaction ownership, pipeline, command side), and SOLID. The model picks it on
its own when application-layer or layering code is to be designed, implemented or reviewed; the review runs in
the `clean-architecture-reviewer` agent, in its own context, and decisions go to the `adr` skill.

## 2. What the skill holds (one line per failure, `drafts/clean-architecture-baseline.md`)

1. Rule catalogue `CA-` with stable IDs and fixed severities, one line each, citing DDD rules by ID where they own
   the principle (Q32). Entries the runs found unaided are there only for stable IDs and severities. (Failure 5.)
2. Pattern contracts for the defects the runs missed, as in `ddd-architect` (contract, minimal .NET shape, local
   choices): persistence errors kept out of the application (D5), domain decisions out of store-reading services
   (D8, G5), command results (D3), cross-cutting concerns in the pipeline (G2), one owner for a variation by type
   (G4). (Failures 1, 2, 3, 6, 7, 9.) Medium freedom.
3. Review report in one fixed shape (`assets/review-report.md`): findings table with `path:line` and quoted code,
   Mentoring (one entry per finding: principle, cost here, next step, pattern), Strengths, Waived by the project,
   Decisions needed, Coverage (Q34, Q35). Template, medium freedom. (Failures 4, 5.)
4. Implementation on existing code: never copy a house anti-pattern; default per case (use the right mechanism
   when it exists; add a port, a domain method or one owner of a type variation when missing, as they are local;
   keep the house form for a missing pipeline and report it); a check before the end; a fixed closing section
   *House patterns met*. (Failures 6–9.) Decision rules with one default each.
5. No DDD prescriptions on code with no domain rules (user decision after the baseline note).
6. Tailoring file `.eng-skills/clean-architecture.md`; waivers in ADRs (Q25); before a review, offer to create a
   missing tailoring from inferred values (Q31).

Everything else the model already does: leave it out (SOLID on CRUD code, the mentor tone, waivers and
look-alikes respected). Steer and stabilize; do not explain the domain: no definitions, concepts or tutorials.

## 3. Test cases

`drafts/clean-architecture-gate/`: R2 (review, 12 planted), R3 (CRUD review), R4 (implementation on drifting
code), with their answer keys; R1 as a regression on a good house example. Criterion: `drafts/clean-architecture-decisions.md`.

## 4. Constraints

Frontmatter `name: clean-architecture`, `description` third person, 100–200 words, with "not for"; `metadata.minimum-model:
Sonnet class or above` (Opus also failed the baseline). English. Body under 500 lines, one example from a
domain different from gyms, veterinary, logistics and state property. No scripts. Test material in `drafts/`
and `evals/`. Agent: contract with inputs, output shape and a checkable "done when"; read-only tools; `model:
sonnet`, `effort: high`.

## 5. Where it goes

`skills/clean-architecture/`, `agents/clean-architecture-reviewer.md`.
