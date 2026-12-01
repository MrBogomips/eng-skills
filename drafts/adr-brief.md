# Brief: adr skill and adr-reviewer agent

## 1. Task and who starts it

The `adr` skill writes architecture decision records and keeps the ADR register clean: a new ADR, help
on a draft, superseding an ADR (with archiving), the index. The model picks it on its own when a
decision is to be recorded, and other skills (`ddd-architect`) hand their decisions to it. The
`adr-reviewer` agent reviews a whole register in a separate context, read-only, with a fixed report.

## 2. What the skill holds (one line per failure seen, `drafts/adr-baseline.md`)

1. Register without a template of its own: the agreed structure (`assets/adr-template.md`): frontmatter
   with `rule`, sections Stato, Contesto, Driver, Opzioni considerate, Decisione, Conseguenze (positive,
   negative accettate, rischi), Verifica, Quando rivederla (optional), Riferimenti.
2. Status: a new ADR is `proposed` unless the user states it was accepted, by whom and when.
3. Register with its own template: write in that template as it is, then report the gaps against the
   quality criteria; changing the template is the human's decision.
4. Superseding: the old ADR moves to the archive folder, only its status line changes; archive index
   kept; links to the moved file rewritten; inside the project's SDD workflow when there is one.
5. Reviewer checks the runs missed: superseded ADR still in the active register; ADR without negative
   consequences.
6. Reviewer report: one fixed shape (`assets/review-report.md`), every finding with `path:line`.

Plus, from the decisions (not from a baseline failure, decided by the user):

- Tailoring in `.eng-skills/adr.md` (AGENTS.md rule): register and archive folders, template in use,
  language, ID format, scope vocabulary, index file and field mapping. Created on first use from
  `assets/tailoring.md`.
- Smart index, one line per ADR (ID, title, status, rule sentence, scope, file), generated and checked by
  `scripts/adr_index.py` (stdlib), which keeps the rule column when the template has no field for it and
  flags it when missing or older than the ADR. Deterministic output is why it is a script (S7).

Everything else the model already does: leave it out (facts from the repository, lineage on the newer
ADR, status-line-only edit of the old ADR, contradiction and multi-decision detection, index rows).

## 3. Test cases

R1, R1b, R2, R3 with the criteria in `drafts/ddd-architect-decisions.md` (Gate `adr`); fixtures and
runner in the session scratchpad (`gate-adr/`), to be moved to `evals/` at the end.

## 4. Constraints

- Frontmatter: `name: adr`, `description` (third person, when to use, what it is not for, 100-200 words,
  under 1024 characters), `metadata.minimum-model: Sonnet class or above`. No `version`.
- English (public skill); ADRs are written in the target project's language.
- Body under 500 lines, as short as the list allows; at most one example, from a domain other than
  logistics.
- Agent: `model: sonnet`, tools Read, Grep, Glob, Bash (Bash only to run the index check), never edits.
- Test material outside the skill folder (T7): unit tests in `tests/`, evals in `evals/`.

## 5. Where it goes

`skills/adr/`, `agents/adr-reviewer.md`, `tests/test_adr_index.py`, `evals/adr-*`.
