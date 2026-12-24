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
