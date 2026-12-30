---
name: adr
description: "Writes and maintains architecture decision records (ADRs, MADR, decision logs). Use when an architectural or design decision is to be recorded (\"write an ADR for…\", \"record why we chose X\"), a draft ADR improved, an ADR superseded, deprecated or rejected, a register set up or its index brought up to date, or a whole register reviewed, which it hands to the adr-reviewer agent. Adds a tailoring file, `.eng-skills/adr.md`. Not for the design work behind a decision, nor for other documentation."
metadata:
  minimum-model: Opus class or above
---

# ADR

Needs a model of Opus class or above. On a less capable model, tell the user before going on: there the review report
tends to reach the user reworded.

Every architectural decision ends up in an ADR, whatever method produced it. This skill keeps those
records consistent: one structure, a status that people set, an active register that holds only what is in
force, and an index the model can read instead of every ADR.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the
target project's root, where the script runs. `adr_index.py` below stands for
`python3 "${CLAUDE_SKILL_DIR}/scripts/adr_index.py" --config <tailoring file>`.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill adr`. If it prints a time, call the
same script before the final reply, for whatever reason: `end --skill adr --started <that time> --outcome <outcome>
--mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error stopped it,
`not_run` when it could not start. If it prints nothing, there is no run to record. The mode is `write` for one ADR or
its status, `setup` for a new register, `review` for the whole register.

## 1. Tailoring

Read the project's tailoring file: `.eng-skills/adr.md`, or the path its `AGENTS.md` / `CLAUDE.md` gives;
that path is the `--config` of every script call. The values are the keys of the file's YAML front matter;
keep the keys you do not know. A file in the earlier form, with the values in a fenced `adr-config` block, is
rewritten by `adr_index.py migrate`, which keeps every key, value and comment. When the skill writes (an ADR, the
index, the register's setup), run it on the file first and tell the user; a review leaves the file as it is:
migrate a copy in a temporary folder, pass that copy with `--config`, and offer the migration at the end. If there
is none, create `.eng-skills/adr.md` from
[assets/tailoring.md](assets/tailoring.md), filling every value the repository shows:

- `adr_dir`: the folder that already holds ADRs (`docs/adr`, `docs/decisions`, `adr/`…); `archive_dir`
  next to it.
- `template`: the project's template, when an ADR or a file defines one (often ADR 0000 or
  `template.md`); otherwise `none`.
- `language`, `file_pattern`, `index_file`, `statuses`, `superseded_pattern`: from the existing ADRs and
  index. `superseded_pattern` matches every status that takes an ADR out of force (superseded,
  deprecated, rejected).
- Field names: how the existing ADRs write the status (frontmatter key, `**Status:**` bullet, inline
  `Status:`, or a `## Status` section), and whether a rule field exists (`rule_field: none` if not). List
  alternatives with `|` when old and new ADRs differ.
- `headings`, `consequence_labels`, `labels`: in the register's language, fixed once here so that every
  ADR uses the same words. When [references/](references/) has `presets-<language>.md` for the register's
  language, copy its values.

Ask the user only for what the repository does not show, and tell them the file was created. The file is
committed with the project. A review never creates it: the reviewer infers the values and says so.

When the register is new, settle three more things with the user before the first ADR, each with its default
as the recommended answer, and record them in the tailoring:

- **Scope** (`## Register scope`): what the register holds. Default: decisions about the product being built
  (architecture, design, contracts). Out of it: the tools and working practices used to build it (formatters,
  editor and CI conventions, AI tooling, plugins, team procedures); those go in `AGENTS.md` / `CLAUDE.md`,
  project settings, or project skills and agents.
- **Areas**, when the repository holds more than one product or deployable (a monorepo): one register, one
  numbering, the area in `scope_field` with `scope_values` listing the areas (plus `repo` for decisions that
  span them), and `area_indexes: by-scope`, so `adr_index.py build` writes the master index and one
  `index-<area>.md` per area. An existing register keeps its numbering and layout: propose, never move.
- **Wiring**: propose (as a diff, applied only on a yes) a short section in the project's `AGENTS.md` that
  says where the index is, which area index governs which folders, and that agents read it before changing a
  governed area; and, where a project skill or agent works on one area, a line pointing it to that index.

## 2. Writing an ADR

Before writing, check the decision against the register's scope. A decision outside it (by default, tooling
and working practices) gets no ADR: say where it belongs instead (`AGENTS.md` / `CLAUDE.md`, the project
settings, a project skill or agent) and offer to write it there. The user can still widen the scope in the
tailoring.

1. **File.** The next free ID across `adr_dir` and `archive_dir`, a name that matches `file_pattern`
   (the existing names show the form), in `adr_dir`.
2. **Structure.** With `template` set, follow that template exactly: its headings, field labels and order.
   Do not add sections to it. With `template: none`, use [assets/adr-template.md](assets/adr-template.md),
   with the headings and labels from the tailoring.
3. **Status.** A new ADR is *proposed*, in the register's wording, unless the user said it was accepted,
   by whom and when. Say so in your reply. Accepting is the team's act, not the writer's.
4. **Quality.** Check the draft against [references/rules.md](references/rules.md).
   A decision that adopts, specialises or waives a rule of a method catalogue (`DDD-T3`, `CA-D2`) lists the
   rule's ID in `realizes`: reviewers count a waiver only from an accepted ADR that lists the rule there. When
   the project's template has no such field, say so and treat it as a template gap (step 5).
5. **Template gaps.** When the project has its own template, end your reply with the criteria it has no
   place for and what each loses. Changing the template is the user's decision: propose, never apply.
6. **Index and rule sentence.** Run `adr_index.py build`. Write the decision as one prescriptive sentence of
   at most 25 words: in the `rule` field when the template has one, otherwise in the rule cell of the
   ADR's index row, the only cell of the index edited by hand. Run `adr_index.py build` again, then
   `adr_index.py check`, and fix what concerns the ADRs you touched. The other findings go in your reply.

## 3. Taking an ADR out of force

A changed decision is a new ADR; the old one is never rewritten. An ADR leaves the active register when it
is superseded, deprecated or rejected, and only once people have decided it: the register never says that a
decision in force was replaced by one nobody took.

1. **Superseding:** write the new ADR (section 2). It declares the lineage: `supersedes` in the
   frontmatter, or a sentence in its context when the template has no field. **Deprecating or rejecting:**
   no new ADR; the user's reason goes in your reply and, when the template has a place for it, in the
   status line.
2. If the user has not said who decided it and when (who accepted the new ADR, who deprecated or rejected
   the old one), nothing moves: the new ADR stays proposed and the old one stays untouched and active. Ask
   for the decision (who, when) and for the go-ahead to archive in one question, and stop there. A
   go-ahead to move files is not that decision.
3. Once decided: set the new ADR's status, then change the old ADR's status to the superseded, deprecated or
   rejected wording (with the new ID when superseded). With the skill's structure the status is written
   twice, in the frontmatter and in the status line under the first heading: change both.
4. Move the old ADR to `archive_dir`, keeping its file name (`git mv` in a git repository). When the project
   runs a spec-driven framework, make the move inside its change workflow.
5. Rewrite every relative link to the moved file, in the register, the archive and the project's
   documents (search for the file name), and the moved file's own relative links, which now start one
   folder deeper. Rewriting a link after a move does not change a decision. List in your reply every file
   you changed outside the register.
6. Run `adr_index.py build` and `adr_index.py check`: no broken links, no ADR out of force left in the
   active register.

## 4. Helping with a draft

Check the draft against the quality criteria and propose the changes, criterion by criterion.

## 5. Reviewing the whole register

Run `adr_index.py check` when the tailoring file exists. It is a script, not the model reading every ADR (EFF-4), and it
reads the whole register: it is cheap enough that it is never reduced to the changed ADRs. Check the wiring too: the
`AGENTS.md` section and the pointers in project skills and agents still name the indexes and areas in force; propose the
fixes as diffs. Then hand the review to the `adr-reviewer` agent with the register path, the tailoring file's path when
there is one, and the check's output. The agent reviews in its own context and returns a report in the shape of
[assets/review-report.md](assets/review-report.md). Give the user that report as it is, table included: reworded or
regrouped, two reviews of the same register can no longer be compared.

## Mistakes the checks catch

| Mistake | Why it matters |
|---|---|
| Status set to accepted because the request "sounded decided" | The register then claims a decision nobody took |
| ADR out of force left in the active register | Every later reading loads a decision no longer in force |
| Verification claiming a test that does not exist | The decision looks guarded and is not |
| Index rows edited by hand beyond the rule cell | They drift from the files; regenerate them with the script |
| A reviewed rule sentence still flagged as older than its ADR | Run `adr_index.py build --refresh <ADR path>` after reviewing it |
