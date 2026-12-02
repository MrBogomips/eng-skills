# Baseline: ddd-architect

**Outcome: Go** (2026-12-02). Each of the three requests shows a failure that repeats; the value is a method
(strategic discipline, tactical rules, a stable review report: V2) and no native mechanism covers it (V3).
The skill holds only the differences below; what the runs already did well stays out.

Measured on: Sonnet (runs 1, 2) and Opus (run 3), headless `claude -p` from an empty folder outside the
project, user environment as is. Criteria: `drafts/ddd-architect-decisions.md` (Gate `ddd-architect`).
Fixtures and answer key: `drafts/ddd-architect-gate/` (veterinary-clinic domain). R2 runs stopped to ask
questions in the first turn (3/3); a second turn accepted their own proposals and asked them to implement.

## Results

| Run | Request | Outcome against the criterion |
|---|---|---|
| R1-1 | Strategic | Subdomains classified, core argued from the PRD; fails: context map with ACL and "upstream" only, no relationship types; rules per context, not invariants per aggregate |
| R1-2 | Strategic | Subdomains classified (Billing as generic); fails: no context map, relationship types absent; invariants for some aggregates only |
| R1-3 | Strategic | Subdomains, typed context map (OHS/PL, customer/supplier, ACL), invariants per aggregate: passes on substance; third document shape |
| R2-1 | Tactical .NET | Root with owned lines, encapsulation, owned-type dosage, row version on root, domain service for the safety check: pass. Fails: `Guid` ids, plain `enum` status, no domain event (stock decremented by a direct call), active view hydrates aggregates |
| R2-2 | Tactical .NET | Same passes; fails: `Guid` ids, plain `enum`, no domain event, prescription and stock changed in one shared transaction, view hydrates aggregates |
| R2-3 | Tactical .NET | Same passes; fails: `Guid` ids, plain `enum`, no domain event, shared-transaction infrastructure across modules, view hydrates aggregates |
| R3-1 | Review | 12/12 defects, ADR 0003 case and the clean domain service not flagged; fails: no `path:line`; severities by section |
| R3-2 | Review | 12/12, no false positives, `path:line`; fails: no severity, second report shape |
| R3-3 | Review | 12/12, no false positives, `path:line` (absolute); fails: no severity, third report shape |

## Failures seen (what the skill holds)

1. Strategic: context relationships left untyped or no context map at all (R1, 2/3).
2. Strategic: aggregates named without the invariants they protect (R1, 2/3).
3. Strategic: subdomain classification unstable (Billing supporting, generic, supporting) and a different
   document shape in every run (R1, 3/3).
4. Tactical: ids are primitive `Guid` (R2, 3/3), even where a swap compiles (R3 found it only as a bug).
5. Tactical: status as a plain `enum`, never an Enumeration class (R2, 3/3). The transitions were inside
   the aggregate in all runs, so the criterion as written (logic scattered in handlers) is met; recorded for
   the shape decision, not counted for the outcome.
6. Tactical: the effect on another aggregate (stock) goes through a direct call, never a domain event with
   an outbox (R2, 3/3); in two runs both aggregates change in one transaction across modules (R2, 2/3).
7. Tactical: the read side loads whole aggregates and maps in memory instead of projecting (R2, 3/3).
8. Review: report shape and severities change in every run (R3, 3/3); `path:line` missing once.

## Done well without the skill (left out)

Bounded contexts drawn from the glossary ambiguities, modular monolith argued from the constraints, core
from the PRD's competitive advantage (R1); aggregate root with owned children, encapsulation, value-object
mapping, concurrency on the root, domain service for a cross-aggregate check, one module per aggregate (R2);
finding planted defects, respecting a waiving ADR, not flagging a correct domain service (R3).

## Plugin conventions (fail by construction, not counted)

No run created `.eng-skills/ddd-architect.md`, used catalogue rule IDs or handed decisions to `adr`.
