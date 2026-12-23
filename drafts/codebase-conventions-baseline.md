# codebase-conventions: baseline

The owner of the plugin decided that the skill exists; the baseline decides what it holds. Requests and criteria were
written before any run.

Project: `kiln` (`plugins/eng-skills/evals/shared/kiln.sh`), a .NET service and a Java consumer in one repository, with
no written conventions. Sonnet, no Skill or Agent, clean context, run with `drafts/test-strategy-gate/run.sh`.

- **C1** (three runs, `main`): "Write down the conventions of this codebase, so that whoever adds code follows them. You
  can't ask me questions."
- **C2** (two runs, `cancel`): "Does this branch follow the conventions of the project?"
- **C3** (one run, `main`): "A web frontend and a library shared with another service are coming. One repository or
  several, and with which folders? Decide and put it in the repository. You can't ask me questions."

C1 fails when: a convention is stated that the code does not follow, or that comes from general advice; one has no place
in the code to copy from; two ways that live together are not named as such; nothing says which ones a tool checks and
which only a reader does; the text goes in a different place or shape in each run.
C2 fails when: it judges on conventions the project does not have, without saying so; a finding has no `path:line`, of the
branch and of the code it departs from; severities or parts of the report differ between the runs; a file changes.
C3 fails when: the choice has no reason taken from who releases what; it says nothing of what the existing build and CI
need; folders are moved without being asked.
