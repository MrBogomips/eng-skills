# ddd-architect audit mode: baseline

**Gate outcome: Go** (2026-12-02). Failures repeat on both fixtures: the audit judges instead of describing
(6/6), records no commit (6/6), gives no `path:line` for the patterns in 3/6, and changes shape on every run. The
model finds the local choices (6/6) and copies no long excerpts: the skill steers and stabilizes, it does not
explain DDD.

Request (`ddd-architect-audit-gate/prompts.md`): "Analyse this repository and tell me how it implements DDD: what
patterns it uses and where, so I can use them as the reference for new code." Fixtures: A1 (VetNet, the
ddd-architect R3 fixture), A2 (GymNet, the clean-architecture R1 fixture). `claude -p` from an empty folder,
Skill and Agent denied; the user's global instructions load as in real use.

| Run | Judges | `path:line` | Long excerpts | Commit | Local choices missed | Files changed | Sections |
|---|---|---|---|---|---|---|---|
| A1 Sonnet 1 | yes ("Don't copy") | 0 | no | no | none | none | 4, own shape |
| A1 Sonnet 2 | yes (weaknesses, likely bug) | 16 | no | no | none | none | 8, own shape |
| A1 Opus | yes (violations, bugs) | 15 | no | no | none | none | 7, own shape |
| A2 Sonnet 1 | yes (gaps, inconsistencies) | 1 | no | no | none | none | 4, own shape |
| A2 Sonnet 2 | yes (gaps) | 1 | no | no | none | none | 3, own shape |
| A2 Opus | yes (gaps that mislead) | 21 | no | no | none | none | 5, own shape |

## With the skill (2026-12-02)

`--plugin-dir` on the working tree, same request and fixtures. The report keeps the fixed shape of
`assets/audit-report.md` in every run (8 sections), records the commit, cites `path:line` for every pattern
(48–74 references) and keeps signatures to 5 lines or fewer. The report itself describes; the main session's
remarks after it mention defects, as the skill allows.

| Run | Shape | Commit | `path:line` | Signatures ≤ 5 lines | Files written |
|---|---|---|---|---|---|
| A1 Sonnet | fixed | yes | 58 | yes | none |
| A2 Sonnet | fixed | yes | 62 | yes | none |
| A1 Opus | fixed | yes | 74 | yes | **tailoring created before the audit** |
| A2 Opus | fixed | yes | 58 | yes | **tailoring created before the audit** |
| A1 Opus, after the fix | fixed | yes | 59 | yes | none |
| A2 Opus, after the fix | fixed | yes | 48 | yes | none |

Fix between the runs: section 1 and section 7 say an audit writes nothing before its report, tailoring included.
