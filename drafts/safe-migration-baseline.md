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

## Results (2026-12-24, sonnet, six runs, all exit 0)

| Criterion | Runs |
|---|---|
| S1: new column beside the old one, a trigger keeps them equal, the request takes both names | 3/3, the same design |
| S1: the running copy and the guides' app accounted for | 3/3 |
| S1: the removal waits, with its condition | 3/3, in the `README.md` |
| S1: the removal has a date or an owner | **0/3**; the old name of the request field has no end at all |
| S1: a way back for each step, or the word that there is none | **1/3**, for the first step only |
| S1: something stops the removal from being released too early | **0/3** |
| S2: running copy and guides' app | 2/2 |
| S2: severities, same parts, on the subject | **no**: no severity; five of the six points are about what was already on main |
| S3: both changes, the date that has passed | 1/1 |
| S3: `path:line`, no judgment, what was not read | **no**: files with no line, advice in both sections, nothing on what was not read |

The model runs the first phase well unaided, so the skill explains none of it. It holds: a plan with an owner, a date, a
condition and the way back; a check that refuses a removal with no plan older than the branch; a review with fixed
rules and shape that stays on the change; a survey that does not judge.

## With the skill (2026-12-24, sonnet, judged by sonnet)

| Case | Runs per arm | With | Without |
|---|---|---|---|
| `mg-r1-rename` | 3 | 1.00 | 0.14 |
| `mg-r2-review` | 3 | 1.00 | 0.62 |
| `mg-r3-survey` | 1 | 1.00 | 0.56 |
| `mg-t-*`, six cases | 1, with only | 6 of 6 | not run |

Most graders of `mg-r1-rename` read the plan and the copy of the check, which only the skill produces: the first phase
itself is as sound without it.
