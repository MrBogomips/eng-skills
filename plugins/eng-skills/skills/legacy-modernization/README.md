---
summary: Changes existing code without tests in steps that can be checked, first fixing what it does today, then moving the structure, then changing the behavior, and plans and reviews such work.
---

# legacy-modernization

Changes code that has no tests or no clear boundaries in three steps, each with its commit: tests of what it does today,
the new structure, the new behavior. It also writes the plan for a whole service, and reviews a branch that says it only
moves code.

## Why

An agent asked to clean up old code and change a rule usually gets both right, in a single change. Nobody can then check
that the clean-up changed nothing else, and the comparison with the old code, when there was one, is gone. This skill
keeps the steps apart and leaves the tests in the repository, so that a reader can check each step by itself.

## Use cases

### Clean up and change a rule

- **Context:** a price is computed inside a controller, with no tests, and a discount is to change.
- **Action:** ask for both.
- **Result:** three commits on a new local branch, never pushed: tests that hold on the old code, the move, the new
  discount with its new tests. Results that look like mistakes are kept, named in a test and asked about.

### Plan the work on a service

- **Context:** nobody dares to touch a service that will be worked on for a year.
- **Action:** ask for a plan in the repository.
- **Result:** a plan in the repository: parts by risk and by how often they change, steps with an end that can be
  checked, what is left as it is, and when the work stops.

### Review a move

- **Context:** a pull request says that it only moves code.
- **Action:** ask to review it.
- **Result:** a report by a separate agent, with rules, fixed severities and `path:line`: which results differ and
  whether tests of the old behavior are there. Nothing is changed.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Clean up the price calculation, and start the discount at ten.
Nobody dares to touch this service. Write a plan for the year.
Review this branch: it only moves code.
```

## Inputs and outputs

- **Tailoring file**: `.eng-skills/legacy-modernization.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  `plan`, `steps`, `pinned_with`, `run`, `coexisting`. What nobody confirmed is listed in `proposed`. Written by a
  change or a plan, never by a review.
- **Commits**: one for each step, on a new local branch. When you or the project say not to commit, or
  the files already have uncommitted changes, a patch file for each step.
- **Plan**: one document, in a fixed shape.
- **Review**: findings with [rules](references/rules.md) `LEG-S1` to `LEG-S3` and `LEG-P1` to `LEG-P3`, and a closing
  block a script can read.

## Requirements

- A model of Sonnet class or above.
- git.
- Python 3.9 or later for the optional record of runs, standard library only.

## Limitations

- Tests of today's behavior are worth something once they ran on the old code. Where the project cannot be built, the
  skill writes them and says that they did not run.
- The review compares by reading: it runs neither the old code nor the new.
- Tried on a Spring Boot service with its logic in a controller. Other platforms have not been tried.
- What is wrong with the design is for [`clean-architecture`](../clean-architecture/README.md) and
  [`ddd-architect`](../ddd-architect/README.md), which tests a project needs for
  [`test-strategy`](../test-strategy/README.md), changes that others outside the code see for
  [`safe-migration`](../safe-migration/README.md).

## Agents

- `project-reviewer`: reviews against the rules of this skill in its own context, read-only.
