---
summary: Writes down the conventions of a codebase with the place to copy each from and what keeps it, a tool or a reader, and decides one repository or several.
---

# codebase-conventions

Writes the conventions of a codebase in one document, each with the place to copy it from and what keeps it, and
records which tools check them, whether the system is one repository or several, and the folder of each part.

## Why

An agent asked for the conventions of a project reads them well from the code. It then tends to leave out which ones a
tool checks, to mix in advice that the code does not follow, and to put the text in a different file each time. A
convention that nothing keeps and a rule that nobody follows look the same on the page. This skill keeps them apart, so
that whoever adds code, a person or an agent, knows what fails the build and what only a reader will notice.

## Use cases

### Write them down

- **Context:** the conventions are in the head of whoever wrote the code.
- **Action:** ask to write them.
- **Result:** a guide with one table for each area, and a record that lists the tools in place and those that could keep
  more. What the code does not do yet is marked as new. Tools are configured only when you ask.

### Check a branch

- **Context:** a change comes from somebody new to the code.
- **Action:** ask whether the branch follows the conventions.
- **Result:** a report by a separate agent, with rules, fixed severities and the place of each departure. Defects of
  other kinds stay outside the findings. Nothing is changed.

### Add a part

- **Context:** a frontend and a library shared with another service are coming.
- **Action:** ask for one repository or several, and to put the choice in the project.
- **Result:** the choice with its reason, the folder of each part, who releases it and what builds it.
  Asked only as a question, it is answered and nothing is written.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Write down the conventions of this codebase.
Does this branch follow our conventions?
One repository or two for the new frontend?
Which conventions does this project follow, and what checks them?
```

## Configuration

The settings file is `.eng-skills/codebase-conventions.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. It
holds `guide`, `style`, `checks`, `generated`, `repositories` and `parts`. What is not built yet is marked `planned`, what
nobody confirmed is listed in `proposed`. A design creates it, never a review or a survey; after a plain question the
skill offers it. The file is committed with the project.

## Inputs and outputs

- **Settings file**: `.eng-skills/codebase-conventions.md`, see [Configuration](#configuration).
- **Guide**: the project's own document for contributors when there is one, otherwise `CONTRIBUTING.md`. When
  the conventions are already in `AGENTS.md` or `CLAUDE.md`, that file is the guide. When one of them exists and is not
  the guide, it gets one line that sends there.
- **Review**: findings with [rules](references/rules.md) `CON-G1`, `CON-G2`, `CON-C1`, `CON-N1`, `CON-N2`, `CON-L1` and
  `CON-K1`, and a closing block a script can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.
- **Decisions**: the choice of one repository or several is offered to the project's register.

## Requirements

- A model of Sonnet class or above.
- git, to review a branch.
- Python 3.9 or later for the optional record of runs, standard library only.

## Limitations

- No automatic check of its own: formatters and analyzers of the platform do that, and this skill says which ones run.
- Tried on a repository with a .NET service and a Java one. Other languages have not been tried.
- A branch is compared with what is written or with what at least two places do: a way seen once is no convention.
- Layers belong to [`clean-architecture`](../clean-architecture/README.md), modules to
  [`ddd-architect`](../ddd-architect/README.md), tests to [`test-strategy`](../test-strategy/README.md), comments to
  [`technical-writing`](../technical-writing/README.md), pipelines to
  [`delivery`](../../../ops-skills/skills/delivery/README.md).

## Related skills

- **Pairs with**: [`clean-architecture`](../clean-architecture/README.md), [`ddd-architect`](../ddd-architect/README.md),
  [`test-strategy`](../test-strategy/README.md) and [`technical-writing`](../technical-writing/README.md): the guide links to
  their record or document when the project has one.
- **Pairs with**: [`delivery`](../../../ops-skills/skills/delivery/README.md): the jobs of CI. Its earlier form,
  [`cicd-pipelines`](../cicd-pipelines/README.md), is moving there.
- **Pairs with**: [`adr`](../adr/README.md): records the choice of one repository or several.
- **Reviewer**: [`project-reviewer`](../../agents/project-reviewer.md): reviews against the rules of this skill in its own
  context, read-only.
