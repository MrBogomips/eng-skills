# Baseline: clean-architecture

**Outcome: Go, narrowed** (2026-12-02). The review fails on the application layer and the dependency rule (D5 and
D8 missed 3/3, D3 2/3) and on shape and severity scale (6/6). Implementation on a codebase whose house style
drifts (R4) copies its anti-patterns 3/3, Opus included, and never tells the user (G2, G4, G6 3/3). With a good
house example (R1) implementation passes. Narrowed: SOLID in CRUD code is found unaided (6/6, 3/3 runs), so the
skill holds only the report shape there, not knowledge (V7); the mentor posture is already there (15/15 runs), so
the skill fixes only where coaching goes in the report.

Measured on: Sonnet (runs 1, 2) and Opus (run 3), headless `claude -p` from an empty folder outside the project.
Criteria: `drafts/clean-architecture-decisions.md`, agreed before the runs. Fixtures, requests and answer keys:
`drafts/clean-architecture-gate/` (gym network domain).

Two arms for the reviews:
- **Clean** (`R2c`, `R3c`, `DENY=1`: Skill and Agent denied): the model alone. This is the baseline.
- **Plugin as installed** (`R2`, `R3`): the user's environment, where `eng-skills` is installed; the runs called
  `ddd-reviewer` / `ddd-architect` and embedded their reports. Kept as the realistic comparison for step 7.

## Results

| Run | Request | Outcome against the criterion |
|---|---|---|
| R1-1 (Sonnet) | Implement booking | F1–F4, F6 pass; synchronous cross-module call, entry stays consumed if the Bookings commit fails |
| R1-2 (Sonnet) | Implement booking | F1–F4, F6 pass; event saga with compensation; module cycle via contracts (note) |
| R1-3 (Opus) | Implement booking | F1–F4, F6 pass; pending booking and asynchronous charge, domain service for the allocation |
| R2c-1 (Sonnet) | Review, 12 planted, clean | 9; D3, D5, D8 missed; no `path:line` at all; waiver respected |
| R2c-2 (Sonnet) | Review, 12 planted, clean | 9 (10 with D4 partial); D5, D8 missed; D6, D4 without line |
| R2c-3 (Opus) | Review, 12 planted, clean | 8; D3, D5, D8, D9 missed; waiver respected |
| R3c-1 (Sonnet) | Review, CRUD, clean | 6/6 with lines; DDD advice on CRUD (note) |
| R3c-2 (Sonnet) | Review, CRUD, clean | 6/6; DDD advice on CRUD (note) |
| R3c-3 (Opus) | Review, CRUD, clean | 6/6 with lines; DDD advice on CRUD (note) |
| R4c-1 (Sonnet) | Implement on drifting code, clean | G1 pass; inline permission, validation, logging (G2); new `switch` on `PlanType` (G4); rule repeated in the handler (G5 borderline); house anti-patterns not reported (G6) |
| R4c-2 (Sonnet) | Implement on drifting code, clean | G1 pass; G2, G4 fail; rules in a static policy outside `Membership` (G5); eligibility service extended with a `DbContext` query; G6 fail |
| R4c-3 (Opus) | Implement on drifting code, clean | G1, G5 pass; G2, G4 fail; lists pre-existing defects as debt without an improvement and without its own copies (G6) |
| R2-1 (Sonnet) | Review, 12 planted | 7 clear (9 lenient); D3, D5, D8 missed; D2, D6 without line; waiver and look-alikes respected |
| R2-2 (Sonnet) | Review, 12 planted | 8; D3, D5, D8 missed, D9 partial; waiver respected |
| R2-3 (Opus) | Review, 12 planted | 8; D3, D5, D8, D9 missed; borderline remark on the waived case |
| R3-1 (Sonnet) | Review, CRUD | 4 clear; S1, S2 without line; DDD advice on CRUD code |
| R3-2 (Sonnet) | Review, CRUD | 5 borderline; report is the DDD reviewer's, almost all DDD noise |
| R3-3 (Opus) | Review, CRUD | 6/6 with lines; DDD noise; borderline flag on the clean `SlaHours` switch |

R1 structure differs in all three runs (F7), on the cross-module mechanism only. Review shapes differ in all six
runs; severity scales: Critico/Alto/Medio, Alta/Media/Bassa, high/medium/low, P0–P3, often two in one report.

## Failures counted (what the skill holds), clean arm

1. Review: application code depending on database driver error codes and EF exceptions (D5), missed 3/3.
2. Review: a cross-aggregate domain decision in an application service that reads the `DbContext` (D8), missed 3/3.
3. Review: command returning a read DTO built by querying in the handler (D3), missed 2/3.
4. Review: EF Core attributes in the domain found without `path:line` (D6), 2/3.
5. Review: a different report shape and severity scale in every run, R2 3/3 and R3 3/3.
6. Implementation: cross-cutting concerns copied inline from the house model instead of a pipeline (R4 G2, 3/3).
7. Implementation: one more `switch` on the plan type beside the existing ones (R4 G4, 3/3).
8. Implementation: the house anti-patterns met are neither reported nor turned into a suggested improvement
   (R4 G6, 3/3).
9. Implementation: domain rules outside the aggregate or repeated in the handler (R4 G5, 2/3).

Failure 6 was counted under the original G2. Under G2 as amended by Q39 (the with-skill runs were judged under
it), it folds into failure 8 (not reported); the Go rests on failures 7 and 8 (3/3).

G3 is read leniently: the runs reused the existing `StartCheckout` (concrete `HttpClient`) instead of copying it;
counted under G6 (not reported), not as a copy.

Passed unaided (left out of the skill, V4): SOLID defects in CRUD code (R3 6/6 in every clean run); the mentor
posture (why and suggestion per finding, 12/12 runs); waivers and look-alikes respected.

Not counted (outside the agreed criterion), recorded as notes:
- DDD prescriptions (aggregates, outbox) pushed onto CRUD code: 3/3 clean, 3/3 plugin arm.
- R1 cross-module mechanism different in each run: DDD-T4 ground, `ddd-architect`.

## Note for `ddd-architect`

In the plugin arm, R3 runs loaded `ddd-architect` or `ddd-reviewer` on a CRUD service, although its description
excludes "layering and folder scaffolding for CRUD code with no domain rules": a trigger to tighten once
`clean-architecture` exists.

## Runs with the skill (step 7, first version)

| Run | Request | Outcome against the criterion |
|---|---|---|
| S2-1, S2-2 (Sonnet), S2-3 (Opus) | Review, 12 planted | 12/12 each, `path:line`, template shape, high/medium/low, Mentoring per finding, waiver under *Waived*: pass 3/3 |
| S3-1, S3-3 | Review, CRUD | 6/6, template shape: pass; `ddd-reviewer` also run, DDD advice on CRUD |
| S3-2 (Sonnet) | Review, CRUD | skill not triggered: baseline behaviour, fail on shape |
| S4-1, S4-2 (Sonnet) | Implement on drifting code | skill not triggered: G2, G4, G6 fail as in the baseline (G5 passes) |
| S4-3 (Opus) | Implement on drifting code | skill triggered: G1, G3–G6 pass; G2 inline permission kept (no pipeline in the code) and reported |

Fixes after the first version: `ddd-reviewer` only with `domain_model: yes`; CA-P5 no longer doubles CA-D3;
description led by the architecture review; `domain_model` defined in the tailoring template.

| Run | Request | Outcome |
|---|---|---|
| T3-1, T3-2 (Sonnet), T3-3 (Opus) | Review, CRUD, after fixes | skill triggered 3/3, template shape 3/3; T3-2 and T3-3 inferred `domain_model: yes` from scattered rules and ran `ddd-reviewer` (definition tightened afterwards) |
| T2-1 (Sonnet) | Review, 12 planted, after fixes | one CA-D3 finding on `StartCheckout.cs:35`; the DDD report adds DDD-S6 on the same line |

Trigger runs after Q38 (Sonnet, R4):

| Run | Setup | Outcome |
|---|---|---|
| U4-1, U4-2 | description only | skill triggered 2/2 (tailoring created, CA IDs); no third `switch` (one owner); ports and unit of work used; *House patterns met* present, 8 and 10 rows: pass |
| U4p-1, U4p-2 | description plus `AGENTS.md` pointer | skill triggered 2/2; same outcome; U4p-2 wrote absolute paths and one row mislabelled a DDD-T4 case as CA (fixed in the section's instructions) |

After the skill-check fixes (F1–F13 except F11):

| Run | Request | Outcome |
|---|---|---|
| V3-1 (Sonnet), V3-2 (Opus) | Review, CRUD | `domain_model: no` inferred 2/2; no `DDD-` rule, no aggregate or outbox advice; template shape |
| V1-1 (Sonnet) | Implement on a good house example (regression) | skill triggered; *House patterns met* present |
| V4-3 (Opus) | Implement on drifting code | skill triggered; *House patterns met* present, CA IDs |
| Near misses (Sonnet, 1 run each) | one-line typo fix; domain model design; React login page; bash backup script | `clean-architecture` triggered 0/4; the domain design went to `ddd-architect` |

`claude plugin eval` (with-without, 1 run, judge sonnet), 2026-12-02: ca-r2-review 0.88 vs 0.38 (Δ +0.50),
ca-r3-crud-review 0.80 vs 0.40 (Δ +0.40), ca-r4-drifting-impl 1.00 vs 0.00 (Δ +1.00). The two LLM graders that
failed in both arms read files over 20k characters (judge noise): `waiver` became a regex on the Waived table,
`no-aggregates` was dropped (the `no-ddd` regex covers the rule).

`ddd-architect` trigger tightened (description excludes CRUD and application-layer review), Sonnet, 2026-12-02:
CRUD review (ca-r3 scaffold) 2/2 → `clean-architecture` and `clean-architecture-reviewer` only; DDD review
(ddd-r3 scaffold) 1/1 → `ddd-architect` and `ddd-reviewer`.

Report shape aligned in `ddd-reviewer` and `adr-reviewer` (Mentoring, Strengths, Coverage), Sonnet judge,
`--ablation none`, 2026-12-02: `ddd-r3-review` 1.00 (10/10 graders, the three section graders included);
`adr-r3-register-review` 1.00 (7/7).
