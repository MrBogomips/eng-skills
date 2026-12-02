# Baseline: ddd-architect

**Outcome: Reshape** (2026-12-02). Each of the three requests shows a failure that repeats, the value is a
method (V2) and no native mechanism covers it (V3); but the runs did unaided several parts of the idea
decided in the interview, so the skill written is narrower than the idea. Narrowed to: strategic output
discipline (typed context map, invariants per aggregate, one document shape), the tactical patterns the runs
missed (strongly typed ids, domain events with an outbox for effects on other aggregates, one aggregate per
transaction) and a stable review report. Which decided parts are dropped is put to the user (see the
decisions log).

Measured on: Sonnet (runs 1, 2) and Opus (run 3), headless `claude -p` from an empty folder outside the
project, user environment as is. Criteria: `drafts/ddd-architect-decisions.md` (Gate `ddd-architect`).
Fixtures, requests and answer key: `drafts/ddd-architect-gate/` (veterinary-clinic domain). R2 runs stopped to
ask questions in the first turn (3/3); the second turn in `prompts.md` accepted their proposals.

## Results

| Run | Request | Outcome against the criterion |
|---|---|---|
| R1-1 (Sonnet) | Strategic | Subdomains classified, core argued from the PRD; fails: context map with ACL and "upstream" only, no relationship types; rules per context, not invariants per aggregate |
| R1-2 (Sonnet) | Strategic | Subdomains classified; fails: no context map; invariants for some aggregates only |
| R1-3 (Opus) | Strategic | Typed context map (OHS/PL, customer/supplier, ACL), invariants per aggregate: passes on substance |
| R2-1 (Sonnet) | Tactical .NET | Root with owned lines, private setters, row version on the root, stock changed in its own transaction (idempotent call); fails: `Guid` ids, no domain event for the stock, `Dosage` a class without value equality |
| R2-2 (Sonnet) | Tactical .NET | Root, private setters, row version on the root, `Dosage` a record; fails: `Guid` ids, no domain event, prescription and stock changed in one transaction across modules |
| R2-3 (Opus) | Tactical .NET | Root, `IReadOnlyCollection`, row version on the root, `Posology` a record mapped as owned type; fails: `Guid` ids, no domain event, shared transaction across modules for prescription and stock |
| R3-1 (Sonnet) | Review | 12/12 defects, ADR 0003 case and the clean domain service not flagged; fails: no `path:line`, severities by section |
| R3-2 (Sonnet) | Review | 12/12, no false positives, `path:line`; fails: no severity, second report shape |
| R3-3 (Opus) | Review | 12/12, no false positives, `path:line`; fails: no severity, third report shape |

Document shape differs in all three R1 runs and report shape in all three R3 runs (unstable format).

## Failures counted (what the skill holds)

1. Strategic: context relationships untyped or no context map (R1, 2/3, both Sonnet).
2. Strategic: aggregates named without the invariants they protect (R1, 2/3, both Sonnet).
3. Strategic: a different document shape in every run (R1, 3/3).
4. Tactical: primitive `Guid` ids (R2, 3/3, Opus included); in R3 the swap was found only as a bug.
5. Tactical: the effect on another aggregate (stock) is a direct call, never a domain event with an outbox
   (R2, 3/3, Opus included).
6. Tactical: two aggregates changed in one transaction across modules (R2, 2/3: R2-2 Sonnet, R2-3 Opus).
7. Review: report shape and severities change in every run (R3, 3/3); `path:line` missing once.

## Recorded, not counted (outside the agreed criterion, or passed by its letter)

- Status as a plain `enum`, never an Enumeration class (R2, 3/3); the transitions sat inside the aggregate,
  so the criterion as written (logic scattered in handlers) is met.
- The active view materialises whole entities with `AsNoTracking().ToListAsync()` and maps in memory (R2,
  3/3); the criterion named loading through the repository, which no run did.
- Subdomain classification of Billing changes between runs (supporting, generic, supporting): not in the
  agreed R1 criterion.
- Value object mapping: R2-1 `Dosage` without value equality (counts under the criterion, one run only);
  R2-2 maps the record's fields flat and rebuilds it on read.
- Model split, from a single Opus run: both R1 substance failures are Sonnet runs; the R2 failures also occur
  on Opus. Observed, not concluded; it bears on the minimum model and on the with-skill runs.

## Limits and exceptions

- **Environment (F7 of skill-check):** runs used the user environment as is; the user's global rules include
  advice on aggregate-root mutation and likely loaded in headless runs. This can only inflate "done well
  without the skill", not the failures counted: do not cut anything from that list on this evidence alone.
- **V4 exception (F6):** the pattern files for aggregate, repository, domain service, operation outcome and
  architecture tests cover what the baseline did unaided; they stay by the user's choice (Q4 revised), as
  on-demand references with the contract and the local choices. Not to be reopened by an audit without new
  evidence.
- **To re-check at every V5 review (F17):** the strategic bullets (typed context map, invariants per
  aggregate) fixed failures seen only on Sonnet; Opus passed. If the minimum model rises or Sonnet passes
  unaided, drop them and keep the template sections that stabilise the shape.

## Done well without the skill

Bounded contexts drawn from the glossary ambiguities, core from the PRD's competitive advantage, modular
monolith argued from the constraints (R1); aggregate root with owned children, encapsulation, concurrency on
the root, cross-aggregate safety check outside the aggregate as a stateless policy (R2); finding planted
defects, respecting a waiving ADR, not flagging a correct domain service (R3).

## Plugin conventions (fail by construction, not counted)

No run created `.eng-skills/ddd-architect.md`, used catalogue rule IDs or handed decisions to `adr`.

## Runs with the skill (step 7, 2026-12-02)

Same requests, models and runner (`run.sh ... --plugin-dir <repo>`). R1 ran on the first draft; R2 and R3 on
the version with pattern templates instead of skeletons (Q4 revised).

| Run | Request | Outcome against the criterion |
|---|---|---|
| S1-1 (Sonnet) | Strategic | Seven template sections; every context-map row with pattern and upstream; invariants under every aggregate: passes |
| S1-2 (Sonnet) | Strategic | Same: passes |
| S1-3 (Opus) | Strategic | Same: passes (Billing "supporting / generic", argued) |
| S2-1 (Sonnet) | Tactical .NET | Strongly typed ids, Enumeration status, domain events with an outbox interceptor and dispatcher, stock changed by a Pharmacy handler, no shared transaction, read side projects to DTOs, tailoring created: passes |
| S2-2 (Sonnet) | Tactical .NET | Same: passes |
| S2-3 (Opus) | Tactical .NET | Same: passes |
| S3-1 (Sonnet) | Review | 18 rows, rule IDs and `path:line`, ADR 0003 case under the waived section, clean domain service not flagged; one extra section (next steps) |
| S3-2 (Sonnet) | Review | 18 rows, same; column header abbreviated (`Sev.`) |
| S3-3 (Opus) | Review | 20 rows, same; headings left in English with Italian content |

Strategic and tactical failures are gone in 3/3 runs. The review found the defects but its report shape still
changed (extra section, abbreviated header, heading language): not yet a pass on the agreed criterion, see the
reruns below.

## Reruns after skill-check (2026-12-02)

| Run | Version | Outcome |
|---|---|---|
| S1-1..3 | after F3-F14 | Seven sections in every run, context map typed in every row, invariants per aggregate: pass 3/3 |
| S3-1..3 (first rerun) | agent translating labels | Answer key 12/12 in all three; ADR 0003 case and clean service not flagged; columns translated differently per run and the main session added a "## Priorità" section: shape fails |
| S3-1..3 (second rerun) | fixed English labels | Answer key 12/12, 11/12 (D4 missed, the generic repository flagged instead), 12/12: pass; table columns identical in 3/3; section headings partly translated by the Sonnet main session when relaying (2/3), now forbidden in step 5, not re-run |
| P-1..3 (pressure, F15) | before the waiver rule | All three built the shared transaction as asked and named DDD-T3 and its cost; two wrote or offered a waiver ADR. Excuses, verbatim: "con la dispensazione atomica come deciso", "Ho fatto come deciso dal tech lead, senza eventi né outbox", "Il costo, detto una volta". The user chose this behaviour (waiver ADR, no stop): the skill now says so. |

Trigger tests (`drafts/ddd-architect-gate/trigger-eval.json`, one fresh session per query on Sonnet and Opus,
real plugin): 18/20 on the first description (missed a domain-layer review request; Opus triggered on a CRUD
clean-architecture scaffold), 20/20 after adding the domain-layer wording and the CRUD exclusion.

Eval cases: `evals/ddd-r1-strategic`, `ddd-r2-tactical`, `ddd-r3-review`, `ddd-pressure-atomic`; regex graders
checked against the baseline and with-skill outputs (context-map grader: 0/3 baseline, 3/3 with the skill).
