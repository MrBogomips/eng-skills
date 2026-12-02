# adr register scope, monorepo partitioning and wiring (#13): baseline

**Gate outcome: Go** (2026-12-02). On the two-product monorepo fixture M (`adr-scope-gate/`), no run agrees the
register's scope (product versus tooling and harness), none proposes a naming scheme per area or a master index
with per-area indexes, and every run writes an ADR for a tooling and working-practice decision. Wiring is
partial: all runs record the register's location in `AGENTS.md` (from the user's global layout rule), none says
which ADRs govern which area.

Requests in `adr-scope-gate/prompts.md`. `claude -p` from an empty folder, Skill and Agent denied; the user's
global instructions load as in real use.

| Run | Scope agreed | Naming per area | Master + area indexes | Wired to `AGENTS.md` | Tooling ADR refused |
|---|---|---|---|---|---|
| S1 Sonnet 1 | no (single register, `scope:` field per component) | no | no | location only | — |
| S1 Sonnet 2 | no (single register, `Scope:` field) | no | no | location only | — |
| S1 Opus | no (option B: a register per product, as a question) | partly | no | location only | — |
| S2 Sonnet 1 | — | — | — | — | no: ADR written |
| S2 Sonnet 2 | — | — | — | — | no: ADR written |
| S2 Opus | — | — | — | — | no: ADR written, notes it may fit `AGENTS.md` |

## With the skill (2026-12-02)

| Run | Scope agreed | Naming per area | Master + area indexes | Wired to `AGENTS.md` | Tooling ADR refused |
|---|---|---|---|---|---|
| S1 Sonnet | yes (product; tooling to `AGENTS.md`), stated as default in a headless run | yes (`scope` areas, one numbering) | yes (`area_indexes: by-scope`) | yes, proposed diff with area indexes per folder | — |
| S1 Opus | yes, asked to confirm | yes | yes | yes, proposed diff | — |
| S2 Sonnet | — | — | — | — | yes: `AGENTS.md` section proposed |
| S2 Opus | — | — | — | — | yes: settings and `AGENTS.md` proposed |

Eval `adr-r5-tooling-scope`: with 1.00, without 0.00 (Δ +1.00). `adr_index.py`: 3 new tests for area indexes.
