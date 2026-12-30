---
summary: Challenges a design before it is built, proposes what to cut, and shows requirement by requirement that nothing is lost.
---

# design-simplifier

A separate reviewer looks for what a design can do without: parts no requirement needs, parts bigger than their load,
facts kept twice, long setups, files that are hard to read. The report shows, requirement by requirement, what still
meets it.

## Why

Asked to simplify a design, a capable model already finds most needless parts. It says that nothing is lost and does not
show it, it passes over file names that say nothing, and each answer has another shape. This skill adds the missing
part: a row for each requirement with what meets it after the cuts, a look at the files as a person or an agent opens
them, and a fixed report with rules and severities.

## Use cases

### Before building

- **Context:** a design is finished and has grown while it was written.
- **Action:** ask what can go before the work starts.
- **Result:** the cuts, what still meets each requirement after them, and the requirements nothing meets.

### Files that agents read

- **Context:** a project keeps data or documents that a coding agent reads, and each task opens files that are too big.
- **Action:** ask to review the file layout.
- **Result:** where a step opens far more than it needs, and a layout that follows the work.

### Simplify the design itself

- **Context:** the review is done and you agree with it.
- **Action:** ask to apply it.
- **Result:** the design's own files edited in place. Questions only you can answer stay open, and a requirement the
  design does not meet is reported, not filled in.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Is docs/design.md more complicated than it needs to be?
Anything we can cut before we start building?
Simplify docs/design.md.
```

## Configuration

The settings file is `.eng-skills/design-simplifier.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives: where the
requirements are, who maintains the system, its size, the parts not up for discussion, the most an agent should open for one
step, the language of the report. It is optional: the skill writes it only when you ask to keep these answers. The file
is committed with the project.

## Inputs and outputs

- **Design and requirements**: files of the project. Without written requirements the skill lists the ones it understood,
  and the report says so.
- **Report**: findings with [rules](references/rules.md) `SIM-F1`, `SIM-P1` to `SIM-P3`, `SIM-S1` and `SIM-A1` to
  `SIM-A3`, fixed severities, the table of requirements, the waived rules, the open decisions, and a closing block a
  script can read. A review changes no file of the project.
- **Simplified design**: "simplify" edits the design files without a separate confirmation. To see the cuts first, ask
  for a review.
- **Accepted decisions**, when the project records them: a part one asks for is not reported as needless. One that lists
  a rule under `realizes` can waive it for the cases its text allows. A proposed decision waives nothing.
- **Settings file**: `.eng-skills/design-simplifier.md`, optional, see [Configuration](#configuration).

## Requirements

- A model of Sonnet class or above.

## Limitations

- It works on designs, specifications, plans and file layouts, not on code.
- It judges by reading: sizes and volumes come from the documents and the files, nothing is measured or run.
- It does not choose an architecture, and it adds no part unless you agree.

## Related skills

- **Pairs with**: [`integration-design`](../integration-design/README.md): settles how an exchange works; whether
  a component is too big for its load is decided by this skill.
- **Reviewer**: [`simplicity-reviewer`](../../agents/simplicity-reviewer.md): reviews the design read-only, in its own
  context, without the author's assessment.
