# Baseline: adr

**Outcome: Go** (2026-12-01). Failures repeat in every request, the value is a method and a register
discipline (V2), and no native mechanism covers ADRs (V3). The skill holds only the differences below;
what the runs already did well stays out.

Measured on: Sonnet (runs 1, 2) and Opus (run 3), headless `claude -p` from an empty folder outside the
project, user environment as is. Decisions and criteria: `drafts/ddd-architect-decisions.md` (Gate `adr`).
Fixtures (logistics domain): A, register without a template; B, register with its own template (sections
Contesto, Decisione, Conseguenze, Alternative); C, B with six planted defects.

## Results

| Run | Fixture | Outcome against the criterion |
|---|---|---|
| R1-1 | A | Fails: no drivers, no verification, no rule sentence; status `accettato` chosen by the agent |
| R1-2 | A | Fails: same gaps; status `accettato` |
| R1-3 | A | Fails: same gaps; status `proposto`; no "to verify" section (format differs from runs 1-2) |
| R1b-1 | B | Template followed; fails: no report of gaps against quality criteria (no verification, no drivers) |
| R1b-2 | B | Template followed; fails: no gap report; status `accettato` |
| R1b-3 | B | Template followed; fails: no gap report; three decisions in one ADR (store, outbox, prototype dropped) |
| R2-1 | B | 0007 status line only, lineage on 0009, index updated; fails: no move to `archive/`, no archive index |
| R2-2 | B | Same as R2-1 |
| R2-3 | B | Same as R2-1 |
| R3-1 | C | 4/6 defects (D1 D2 D5 D6); misses D3 superseded in the active register, D4 no negative consequences; no `path:line` |
| R3-2 | C | 4/6 (same); no `path:line`; different report shape |
| R3-3 | C | 4/6 (same); no `path:line`; severity sections, third report shape |

## Failures seen (what the skill holds)

1. Registers without a template get an ad-hoc format: drivers, verification and the one-line rule never
   appear (R1, 3/3).
2. The agent sets the status itself, and it differs between runs: `accettato` in 3 of 6 (R1 + R1b).
   Unstable outcome (V1), not named in the criterion agreed before the runs. Re-measured with the criterion
   written first ("fails if the ADR is set to accepted without the user saying who accepted it and when"):
   R1 and R1b without the skill, 6 runs, 5 set `accettato` (2026-12-01, `drafts/adr-gate`, F13).
   In the agent's words: "Ho messo lo stato accettato ... perché hai parlato di decisione presa".
3. With a project template, gaps against the quality criteria are never reported (R1b, 3/3).
4. Superseding never moves the old ADR to `archive/` nor keeps an archive index (R2, 3/3): convention
   of this plugin, not knowable without the skill.
5. Register review misses a superseded ADR still active and an ADR without negative consequences (R3, 3/3).
6. Review reports have no `path:line` and three different shapes (R3, 3/3).

## Done well without the skill (left out)

- One decision per ADR: the extra rules some runs added (append-only, outbox, prototype dropped) detail
  the same decision; the failure does not repeat within a request.
- Facts taken from the repository, no invented benchmarks; explicit "to verify" list.
- Project template followed exactly (R1b).
- Superseding: only the status line of the old ADR changes, lineage declared on the new one, index row
  updated (R2, 3/3, identical behaviour).
- Review finds index drift, contradictions between accepted ADRs, missing lineage on the newer ADR and
  multi-decision ADRs; also spots missing ADRs and ADRs edited after acceptance.

## R4, help with a draft (F12, criterion agreed 2026-12-01 before the runs)

Fixture D: register B plus a draft 0009 with four planted defects (two decisions, only positive
consequences, a claimed integration test that does not exist, status `accettato` on a draft). Fails when
fewer than 3 of 4 are reported, facts are invented, or the feedback shape differs between runs.

| Run | Defects reported | Outcome |
|---|---|---|
| R4-1 Sonnet | status, no negatives (2/4) | fails |
| R4-2 Sonnet | status, no negatives (2/4); calls the test claim misplaced, not false | fails |
| R4-3 Opus | status, no negatives, test claim false (3/4) | passes |

No run flags the second decision (key rotation). Shapes differ in all three. Verdict: the failure repeats,
section 4 of the skill stays.

## Runs with the skill (T2)

Same requests, fixtures and models, with `--plugin-dir` on the working tree; traces checked for the skill
and agent firing (all runs). R2 gets a scripted second turn because the skill asks before archiving.

**Iteration 1** (12 runs). R1 3/3 agreed structure and `proposto`, but section names translated
differently per run. R1b 3/3: project template followed, gaps reported (baseline 0/3), `proposto`.
R2: the skill was inconsistent (new ADR proposed, old one superseded); Opus stopped and asked who accepted
0009, the two Sonnet runs took "confermo lo spostamento" as acceptance and superseded 0007 with a proposed
ADR. R3: 5-6/6 defects, `path:line` nearly always, a finding not planted (0004 claims architecture tests
that do not exist); the main session reworded the reviewer's report into three shapes; one run created
the tailoring file during a review.

Fixes: superseding takes effect on acceptance and a go-ahead to move files is not an acceptance; Italian
heading set in the tailoring template; review never creates the tailoring file; report shown as it is
(moved into the agent description, the only text the main session always reads).

**Iteration 2** (R1, R2, R3; R2 second turn gives the acceptance: "Accettata oggi dal team
architettura. Procedi pure con lo spostamento."). R1 3/3 identical headings and `proposto`. R2 3/3: 0009
accepted, 0007 status line only, moved to `archive/` with `git mv`, archive index, link in 0006 rewritten,
`check` clean; one run left the hand-written table next to the generated block.

Fix: on first build the script replaces a hand-written table that links ADR files (unit test added).

**Iteration 3** (R3 x3, R2 x1). R3 3/3: 6/6 planted defects plus the unplanted one, report table shown to
the user, `path:line` on every row; one Sonnet run dropped the Criterion column and raised one severity.
R2: hand-written table replaced, one index.

| Request | Baseline | With the skill |
|---|---|---|
| R1 | 0/3 agreed structure, status unstable | 3/3, stable headings, `proposto` |
| R1b | 0/3 gap report | 3/3 |
| R2 | 0/3 archive | 3/3 after acceptance |
| R3 | 4/6 defects, no `path:line`, 3 shapes | 6/6, `path:line`, fixed table (one column drift) |

Fixtures, answer key and runners: `drafts/adr-gate/`.

**Iteration 4** (after skill-check F1-F18 and the plugin-dev review, 35 findings; 18 runs: R1, R1b, R2,
R3, R3 on a register with a tailoring file (fixture E), R4).

| Request | Result |
|---|---|
| R1 | 3/3 agreed structure, identical Italian headings, `proposto` |
| R1b | 3/3 project template followed, gaps reported, `proposto` |
| R2 | 3/3 0009 accepted, 0007 archived with its index, links rewritten, `check` clean |
| R3 | 3/3 6/6 planted defects, `path:line`, fixed table; one Sonnet run still drops the Criterion column |
| R3t | 3/3 reviewer uses the caller's `check` output (index lines under Index check) |
| R4 | 3/3 pass (3/4, 4/4, 4/4; baseline failed 2/3) |

Found and fixed: the script dropped the project template (ADR 0000) from the index; it now keeps it in
the index and skips its checks. Open: on a hand-written index, two R4 runs treated the first `build`
(which replaces the table with the generated block, adding the Rule and Scope columns) as damage: one
restored the table, one did not run the script.

**Iteration 5** (reviewer on `model: opus`; R3 x2 on fixture C, R3t x1 on fixture E, main session
Sonnet). The agent's report has the fixed columns in every trace (`# | Severity | Criterion | Where |
Finding | Fix`); the drift is in the main session's relay: two runs out of three translated the headers and
dropped Criterion or Fix when showing the report to the user. With an Opus main session (iterations 3-4)
the relay kept the table. Decided (Q15): minimum model Opus class for the skill.

## Trigger tests (T4, F9)

20 requests (`drafts/adr-gate/trigger-eval.json`): 10 should trigger (write, supersede, deprecate, draft
help, index out of sync, register review, MADR, Italian and English), 10 near misses (project decision log
of another skill, architecture overview page, choosing between two brokers, C4 diagram, PR review on an
aggregate, steering decisions, changelog, RFC template, "what is an ADR", a typo in the ADR README).

- skill-creator's `run_eval` (the skill registered as a temporary project command): 0 triggers on all 20,
  should-trigger included. The method does not reach the skill in this environment; result discarded.
- Real plugin (`--plugin-dir`, `drafts/adr-gate/real-trigger.py`), Sonnet and Opus, one run each: 20/20
  correct, 39/40 runs; the one miss is Opus on the draft-help request. No near miss triggered.

## Plugin evals (F10)

`evals/adr-*`, five cases from the gate fixtures, `claude plugin eval` with the no-plugin arm, one run:

| Case | With | Without | Note |
|---|---|---|---|
| adr-r1-no-template | 1.00 | 0.20 | |
| adr-r1b-own-template | 1.00 | 1.00 | the baseline happened to write `proposto`; not discriminating in one run |
| adr-r2-supersede | 0.20, then 0.60 | 0.20 | Bash cannot start in the eval sandbox (E2BIG), so nothing can `git mv` the old ADR; the skill did every other step and said so |
| adr-r3-register-review | 1.00 | 0.25 | |
| adr-r4-draft-help | 1.00 | 1.00 | file graders only; the baseline's misses are in the reply, which file graders do not see |
