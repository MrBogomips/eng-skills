---
summary: Keeps on record how a project tests, writes and reviews tests against that record, and flags skipped tests with no reason, no date or a past one.
---

# test-strategy

Settles how a project tests and keeps the answer in one file with fixed keys. New tests follow it, an independent
reviewer judges against it, and a small check flags skipped tests with no reason, no date or a past date.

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
  enabled or dated. Existing tests may change; none is deleted without asking you.

### Write the tests of a change

- **Context:** a branch adds a behavior and has no tests.
- **Action:** ask for its tests.
- **Result:** tests that follow the choices on record. A test that fails because the code is wrong stays red, and the
  reply opens with it.

### Review the tests of a branch

- **Context:** the tests pass, and you want to know whether they prove anything.
- **Action:** ask to review them before the merge.
- **Result:** a report by a separate agent, which also breaks a copy of the code, when the
  project's tools are available, to see whether a test notices.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Decide how we test this system.
Write the tests for this branch.
Review the tests of this branch before we merge.
What do our tests replace with mocks?
```

## Configuration

The settings file is `.eng-skills/test-strategy.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. It is created
when you settle the strategy or have tests written; a review or a survey does not create it. Written for the tests of one
change, it holds only the keys that change needs. The file is committed with the project.

Its keys are in the YAML front matter: levels, what a unit is, what is real and what is replaced, isolation, clock,
end-to-end flows, test data, tools. Property-based and mutation testing are on for the places you name, or `none`. Values
nobody confirmed yet are listed in `proposed`.

## Inputs and outputs

- **Settings file**: `.eng-skills/test-strategy.md`, see [Configuration](#configuration).
- **Guide**: one document for people, the project's own when there is one, at the path in the key `guide`, and one line in
  `AGENTS.md` or `CLAUDE.md` that sends to it.
- **[Check](references/checks.md)** `skipped-tests`, a script copied to `.eng-skills/test-strategy/skipped_tests.py`. It
  fails when a skipped test has no reason, no date, or a past one. The date goes in the reason, `YYYY-MM-DD`, the last
  good day: `[Fact(Skip = "The scanner is being repaired. Until 2027-03-31")]`. Exit 0 passed, 1 failed, 2 not run. When
  the project has CI, it goes in the job of the tests.
- **Review**: findings with [rules](references/rules.md) `TST-S1` to `TST-S9`, `TST-D1` and `TST-D2`, fixed severities,
  and a closing block a script can read; a defect of the code has no rule. It writes nothing in the project. When there
  is a `.eng-skills/legacy-modernization.md`, it reads there which tests fix what old code does.
- **Survey**: tests by level, skipped tests and what is replaced, with counts and `path:line`, and no findings.
- **Decisions**: offered to the project's register; without one they stay in the settings file.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later, standard library only.
- To run the tests: the project's toolchain, and Docker when its tests start containers.

## Limitations

- The check reads C# and Java. In a project with neither it exits 2, so the skill does not add it there: it writes the
  same check with the project's own tools, or says that skips are not checked.
- A reason written as a constant is reported as a notice, not checked. A skipped class counts as one skip.
- It does not see skips under a condition or decided while the test runs, TestNG's `enabled = false`, xUnit's `Explicit`,
  or most attributes the project defines itself.
- It does not measure coverage and does not look into why one test fails.
- Tests of the user interface are out of scope.
- A review builds and runs the code of the branch on your machine, in a copy. If you do not trust that code, ask for a
  review by reading only.

## Related skills

- **Pairs with**: [`ddd-architect`](../ddd-architect/README.md) and [`clean-architecture`](../clean-architecture/README.md):
  architecture tests.
- **Pairs with**: [`legacy-modernization`](../legacy-modernization/README.md): tests that fix what old code does before it is
  changed; its plans link to this record.
- **Pairs with**: [`codebase-conventions`](../codebase-conventions/README.md): leaves what is tested, and how, to this skill.
- **Pairs with**: [`adr`](../adr/README.md): when it is installed, records the choices that are hard to take back.
- **Reviewer**: [`test-reviewer`](../../agents/test-reviewer.md): reviews tests in its own context. It runs and breaks only a
  copy of the project, in a temporary folder.
