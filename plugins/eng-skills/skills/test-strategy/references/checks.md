---
checks:
  - id: skipped-tests
    run: "python3 .eng-skills/test-strategy/skipped_tests.py"
    rules: [TST-S7]
---

# Executable checks

Copy [`scripts/skipped_tests.py`](../scripts/skipped_tests.py) to `.eng-skills/test-strategy/skipped_tests.py`. It needs
Python 3.9 or later and nothing else, and reads C# and Java.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such and is never read as passed. The output ends with the findings block of the reviewer's report,
`source: check`.

The reason and the date go in the text of the attribute, the date as `YYYY-MM-DD`, the last day the skip is good for:

    [Fact(Skip = "Waits for the price list. Until 2027-03-31")]
    @Disabled("Waits for the price list. Until 2027-03-31")

Finds a skip with no reason, with no date, or past its date: `Skip = "..."` and `[Ignore]` in C#, `@Disabled` and
`@Ignore` in Java.

Does not see:

- a skip under a condition (`@DisabledOnOs`, `SkipWhen`) or decided while the test runs (`Assert.Skip`, assumptions);
- a test commented out or deleted;
- other languages: when the project has tests in one, say in the reply that they are not checked;
- folders named `bin`, `obj`, `target`, `build`, `out`, `node_modules`, and those that start with a dot.

A reason that is a constant is a `notice:` line, not verified. So is a whole class skipped, which counts as one.

## In CI

It takes a second and needs no build: run it in the job of the tests, before them. It depends on the date too, so it can
turn red with no change in the code: that is its purpose. Where a red check must not stop unrelated changes, run it on a
schedule instead, where a failure reaches the people who own the tests.

When the project has no CI, do not choose one for it: give the command in the reply, as a check nobody runs yet.
Which jobs a change runs, and where the full run stays, are the pipeline's design (EFF-1). `runs` in the tailoring says
what the project chose: a level that does not run for every change runs in full on the integration branch.
