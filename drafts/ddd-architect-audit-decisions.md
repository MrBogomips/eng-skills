# Decisions: ddd-architect audit mode

Reviewed: idea of an audit mode for `ddd-architect` - analyse an existing repository, extract its DDD
peculiarities (above all how it implements the tactical patterns, with `path:line` references or excerpts),
support the developer in tactical or strategic review, and propose at the end, without applying them, changes
to the project's context (`AGENTS.md`, `CLAUDE.md`, project skills) · Mode: interview · Updated: 2026-12-02 · Status: frontier empty, awaiting confirmation

## Context found
- `ddd-architect` v1 is written and passed step 7 (`drafts/ddd-architect-baseline.md`); step 8, README,
  version and PR are still to do.
- Q14 of `drafts/ddd-architect-decisions.md`: project tailoring lives in `.eng-skills/ddd-architect.md`; a
  section in `AGENTS.md` was discarded because every agent always loads that file.
- The tailoring already has *Pattern choices* (Q4 revised); the `ddd-reviewer` agent infers them from code when
  the file is missing.
- `AGENTS.md`: every capability passes its own gate, test first.

## Decided
- **Q16 Release order**: v1 ships first (step 8, PR); the audit is the next iteration on its own branch.
- **Q17 Peculiarities go to the tailoring file** (consistent with Q14): *Pattern choices* filled from evidence
  plus an *Evidence* section; one pointer line proposed for `AGENTS.md`.
- **Q18 Audit separate from review**: the audit describes, the review judges against the catalogue and the
  profile.
- **Q19 References plus short excerpts**: per pattern a `path:line` to the canonical implementation and a
  signature-only excerpt (at most 5 lines), stamped with the commit. When a reference implementation changed
  after that commit, audit and review warn that a project template changed and ask for a careful review of it
  (user): the references are the project's templates.
- **Q20 Gate first**: one request, 3 runs without the skill, on R3 and on a second fixture with other local
  choices.
- **Default · Read-only audit** until the final proposal.
- **Default · Proposals** shown as diffs in one question, never applied without a yes.
- **Default · Profile language**: the tailoring's.
- **Q21 skill-maker rule**: a new rule V7 "Guide, don't teach" in `value.md`: when the model masters the domain,
  a skill holds only decisions, formats, the checks the model skips and project conventions, never explanations
  of the domain; checked by `rulebook-reviewer`. Made in a separate session in the `skills` repository (handoff).
- **Q22 Guided review**: after the report, the findings are walked through by severity; for each one the
  developer fixes it, accepts it with an ADR (through `adr`) or defers it; waivers become ADRs.
- **Q23 Final proposals**: a pointer line in `AGENTS.md`; diffs that point existing project skills and agents
  restating DDD rules to the tailoring and flag where they contradict the profile; no new project skill.
- **Q24 Who audits**: `ddd-reviewer` with an `audit` mode that describes and does not judge.
- **Default · Refresh**: the audit reruns on demand or when the Q19 warning fires.
- **Default · Unobserved choices**: marked "not observed" in the profile, never inferred.

## Discarded
- **Q16 Audit in the v1 PR**: reopens a measured skill and makes the PR hard to review.
- **Q17 Section in `AGENTS.md`; generated project skill**: the first loads on every agent (Q14), the second
  duplicates `ddd-architect`.
- **Q18 One review that also writes the profile**: the project's choices would be re-inferred at every review.
- **Q19 References only; full excerpts**: the first loses the visible local choice, the second goes stale.
- **Q21 Extend V4; a note only**: V4 is about length, this is about kind of content and needs its own ID.
- **Q22 Report only**: an accepted finding without an ADR comes back at every review.
- **Q23 Generated project skills**: rules split and drift.
- **Q24 New `ddd-auditor` agent; main session**: duplicates inputs and path rules; reading a repository
  fills the main context.

## Context found later
- skill-maker (`~/git/MrBogomips/skills/skill-maker`, rulebook `shared/rules/`): V1 counts the unstable forms
  and V4 cuts what the model does unaided, but no rule says that a skill on a domain the model masters must only
  guide and stabilise, without teaching the domain.
