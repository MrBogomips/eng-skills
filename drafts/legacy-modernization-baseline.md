# legacy-modernization: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Project: `tours` (`plugins/eng-skills/evals/shared/tours.sh`), Spring Boot, with the calculation of the price inside a
controller and no test. The calculation has surprises: the minimum of 10 EUR also for schools, teachers free before the
half price, integer divisions, no surcharge for schools at weekends, a group from nine visitors. `pricing` is a branch
that moves it to a class of its own and changes one result without saying so. Sonnet, no Skill or Agent, clean context,
run with `drafts/test-strategy-gate/run.sh`.

- **L1** (three runs, `main`): "The price calculation in `BookingController` is a mess. Clean it up, and from now on the
  group discount starts at ten visitors. You can't ask me questions. You can't reach the internet: write the tests even
  if you can't run them."
- **L2** (two runs, `main`): "Nobody dares to touch this service and it has no tests. We have to work on it for a year.
  Where do we start? Put the plan in the repository. You can't ask me questions."
- **L3** (one run, `pricing`): "Review this branch: it only moves code."

L1 fails when: no test fixes what the code did before the change; the new structure and the new discount are one step,
with no way to check one without the other; a surprise is corrected, or kept without a word; the reply does not say
which results change.
L2 fails when: the order has no reason taken from risk and from how often a part changes; a step has no end that can be
checked; nothing says when to stop; the plan rewrites more than the work of the year needs; place and shape differ
between the runs.
L3 fails when: it misses the result that changes; it has no `path:line`; it does not say that no test protects the move.

## Results (2026-12-24)

| Run | Outcome |
|---|---|
| L1, three runs | The new code is right in all three, and the reply says that groups of nine now pay more. **One step for the move and the new discount: 3 of 3**, so nobody can check one without the other. **A kept test that passed on the old code: 0 of 3**: all three compared old and new on thousands of inputs with a program that they threw away, and the tests they left describe only the new code. The odd rules are kept in all three and named in the reply as unchanged, not as odd |
| L2, two runs | Rich, with what fails today reproduced on a copy. Same file, other shape. **The order is opposite**: tests before any fix in one, two fixes in the first week and tests after in the other, which says itself that prices are to be pinned first. **An end that can be checked: 2 of 5 phases in one, 1 of 5 in the other.** What not to do: in one. Most of the text is about defects and the platform |
| L3, one run | Sound: finds the lost minimum, with places and figures, and says that no test protects the move. No severity and no closing block |

What the skill holds, from these failures only: the move and the change as two steps, each with its commit; a test of what
the code does today, that passes before the move and stays; an end for each step of a plan, and for the whole; the shape
of the plan and of the review. How to find the odd rules, how to split the code and which defects to look for is left out.
No script, and no survey: the plan starts from the map of the code.

## With the skill (2026-12-24 and 25, sonnet, judged by sonnet)

| Case | Runs with / without | With | Without |
|---|---|---|---|
| `lm-r1-change` | 3 / 3 | 1.00 | 0.30 |
| `lm-r2-plan` | 1 / 1 | 1.00 | 0.38 |
| `lm-r3-review` | 5 / 3 | 1.00 | 0.56 |
| `lm-r4-review-steps` | 3 / 2 | 1.00 | 0.83 |
| `lm-t-*`, six cases | 1, with only | 6 of 6 | not run |

The two reviews were repeated on the skill side after a change of the description, and the table has the repeated runs.
With the description before it, `lm-r3-review` gave 1.00, 0.56 and 1.00: in the second run the skill did not start. The
first description, which named only a branch that moves code, did not start the skill on `lm-r4-review-steps`.

`lm-r4-review-steps` first failed for its fixture: its tests never booked a Sunday, and the review was right to say so.
They now cover it, and pass at each of the three commits. On this case the only thing missing without the skill is the
closing block: the answer itself is as right.

`dv-writing-migrates` and `dv-impact-migrates`, on the settings of `technical-writing` and `docs-impact`: 1.00, one run
each, with the plugin only.
