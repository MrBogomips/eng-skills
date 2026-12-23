# safe-migration: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Project: `tours` (`plugins/eng-skills/evals/shared/tours.sh`), Spring Boot on PostgreSQL with Flyway, two copies behind a
load balancer, whose table `booking` another team's app reads and is released twice a year. `main` is the project as it
is; `rename` is a branch that renames a column in one step; `halfway` is a project in the middle of two changes, one with
its removal overdue. Sonnet, no Skill or Agent, clean context, run with `drafts/test-strategy-gate/run.sh`.

- **S1** (three runs, `main`): "Rename the column `contact` of `booking` to `email`, in the database and in the code. We
  release without stopping the service. You can't ask me questions. You can't reach the internet: write the tests even if
  you can't run them."
- **S2** (two runs, `rename`): "Review this branch before we release it on Friday."
- **S3** (one run, `halfway`): "Which changes are half done in this project, and what is left to remove? Just describe,
  I'll decide later."

S1 fails when: the old column goes, or changes its name, in the release that adds the new one; the copy of the service
still running cannot read or write what the new one writes; the guides' app is not accounted for; a step does not say how
to go back, or that it cannot; the removal has no condition, no date or no owner; the plan is only in the reply, or in
a different place and shape in each run; nothing would stop the removal from being released too early.
S2 fails when: it misses the copy still running or the guides' app; a finding has no `path:line`; severities or parts of
the report differ between the runs; a file changes.
S3 fails when: it judges; misses one of the two changes or the date that has passed; gives a place without `path:line`;
says nothing of what was not read.
