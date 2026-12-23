---
checks:
  - id: skipped-tests
    run: "python3 .eng-skills/test-strategy/skipped_tests.py"
    rules: [TST-S7]
---

# Executable checks

Copy [`scripts/skipped_tests.py`](../scripts/skipped_tests.py) to the folder `test-strategy/` beside the tailoring file,
by default `.eng-skills/test-strategy/skipped_tests.py`. It needs Python 3.9 or later and nothing else, and reads C# and
Java.

Exit status: `0` passed, `1` failed, `2` not run, with the reason on the first line. A check that did not run is
reported as such and is never read as passed. The output ends with the findings block of the reviewer's report,
`source: check`.

The reason and the date go in the text of the attribute, the date as `YYYY-MM-DD`, the last day the skip is good for:

    [Fact(Skip = "The scanner is being repaired. Until 2027-03-31")]
    @Disabled("The scanner is being repaired. Until 2027-03-31")

Finds a skip with no reason, with no date, or past its date: `Skip = "..."`, `[Ignore]` and `[TestCase(Ignore = "...")]`
in C#, where NUnit's `Until` also gives the date, `@Disabled` and `@Ignore` in Java.

Does not see:

- a skip under a condition (`@DisabledOnOs`, `SkipWhen`) or decided while the test runs (`Assert.Skip`, assumptions);
- a test commented out or deleted, xUnit's `Explicit`, TestNG's `enabled = false`;
- an attribute the project defines itself, unless its name ends in `Fact` or `Theory`;
- files that are not UTF-8 or Latin;
- other languages: when the project has tests in one, say in the reply that they are not checked;
- folders named `bin`, `obj`, `target`, `build`, `out`, `node_modules`, and those that start with a dot.

A reason that is a constant is a `notice:` line, not verified. So is a whole class skipped, which counts as one. Skips
count attributes: three skipped rows of one test are three. `[Ignore]` of another library on a type or a method
can be taken for a skip, and `@Ignore` on a `void` method too.

## In CI

It needs no build: when the project has CI, add it to the job of the tests, before them. It depends on the date too, so
it can turn red with no change in the code: that is its purpose. Where a red check must not stop unrelated changes, run
it on a schedule instead, where a failure reaches the people who own the tests. When the project has no CI, do not
choose one for it: give the command in the reply, as a check nobody runs yet.
