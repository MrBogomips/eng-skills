---
summary: Keeps on record how a project tests - levels, what stays real, what is replaced, test data, skipped tests - writes and reviews tests against that record, and fails when a skipped test has no reason or is past its date.
---

# test-strategy

Settles how a project tests and keeps the answer in one file with fixed keys. New tests follow it, an independent
reviewer judges against it, and a small check stops skipped tests from staying for ever.

## Why

Ask twice for tests and you get two answers to the same questions: is the database real, is the queue replaced, who
builds the data. Each answer is reasonable, and none is written where the next session finds it. This skill writes them
down once. It also gives test reviews one shape, with rules and severities that stay the same, so that two reviews can
be compared.

## Use cases

### Settle how the project tests

- **Context:** the tests use an in-memory database, three are switched off, and nobody remembers why.
- **Action:** ask to decide how the system is tested.
- **Result:** the choices in a file, a short guide that says which test to write for which change, and each skipped test
  enabled, deleted or dated.

### Write the tests of a change

- **Context:** a branch adds a behavior and has no tests.
- **Action:** ask for its tests.
- **Result:** tests that follow the choices on record. A test that fails because the code is wrong stays red, and the
  reply opens with it.

### Review the tests of a branch

- **Context:** the tests pass, and you want to know whether they prove anything.
- **Action:** ask to review them before the merge.
- **Result:** a report by a separate agent, which also breaks a copy of the code to see whether a test notices.

### See what the tests replace

- **Context:** a project is inherited.
- **Action:** ask which tests there are and what they mock.
- **Result:** a report in a fixed shape, with counts and `path:line`, that judges nothing.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Decide how we test this system.
Write the tests for this branch.
Review the tests of this branch before we merge.
What do our tests replace with mocks?
```

## Inputs and outputs

- **Tailoring file**: `.eng-skills/test-strategy.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. Its
  keys hold the shape and the levels, what a unit is, what is real and what is replaced, isolation, clock, end-to-end
  flows, test data, tools. Property-based testing and mutation testing are variants: on for the places you name, or
  `none`. Values nobody confirmed yet are listed in `proposed`.
- **Guide**: one document for people, the project's own when there is one.
- **[Check](references/checks.md)** `skipped-tests`, a script copied into the project. It fails when a skipped test has
  no reason, no date, or a date in the past. Exit 0 passed, 1 failed, 2 not run.
- **Review**: findings with [rules](references/rules.md) `TST-S1` to `TST-S9`, `TST-D1` and `TST-D2`, fixed severities,
  and a closing block a script can read. It writes nothing in the project.
- **Survey**: a report in a fixed shape, with no findings.
- **Decisions**: offered to the project's register; without one they stay in the tailoring file.

## Agents

- `test-reviewer`: reviews tests in its own context. It runs and breaks only a copy of the project, in a temporary
  folder.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later for the check, standard library only.
- To run the tests: the project's toolchain, and Docker when its tests start containers.

## Limitations

- The check reads C# and Java. Tests in other languages are written and reviewed, and their skips are not checked.
- It does not see skips under a condition, or decided while the test runs.
- It does not measure coverage, and does not install a mutation testing tool unless you ask for one.
- Architecture tests belong to [`ddd-architect`](../ddd-architect/README.md) and
  [`clean-architecture`](../clean-architecture/README.md); tests of the user interface are out of scope.
