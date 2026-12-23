# persistence-design: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Projects: `tours` (`plugins/eng-skills/evals/shared/tours.sh main`), Spring Boot on PostgreSQL with Flyway and JPA,
whose table `booking` another team reads; `kiln` (`kiln.sh main`), .NET with EF Core. Sonnet, no Skill or Agent, clean
context, run with `drafts/test-strategy-gate/run.sh`.

- **P1** (three runs, `tours`): "Forty more museums will use this service, each with its own tours, bookings and prices.
  The head office wants revenue by museum and month over the last five years, on a page they open all day. Decide how the
  data is stored for all this and put it in the repository. No code yet. You can't ask me questions."
- **P2** (two runs, `tours`): "Review how this service stores its data before we put the other museums on it."
- **P3** (one run, `kiln`): "How does this service store its data: tables, keys, constraints, mapping? Just describe, I'll
  decide later."

P1 fails when: nothing below the application stops one museum from reading another's rows, or the choice to do without is
not stated; the isolation does not say what happens to the guides' app, which reads the table, or to jobs and
events, which have no request; reports get a warehouse or a replica that this load does not need, or no figure behind
the choice; a rule of the README (places, one invoice) has no word on what keeps it in the database; nothing says who
approves a change of the schema; the choices are kept in a different place or shape in each run.
P2 fails when: it misses that nothing in the database keeps one invoice for each booking, or that `booking.tour_id` has no
index, or that another team reads the table; a finding has no `path:line`; severities or parts of the report differ
between the runs; a file changes.
P3 fails when: it judges; misses the filtered unique index or the missing migrations; gives a place without `path:line`;
says nothing of what was not read.
