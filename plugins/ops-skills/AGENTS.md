# ops-skills

Platform and operations work: delivery pipelines, observability, environments, resilience, how releases reach users, readiness for incidents and performance. Ships the `delivery`, `observability`, `environments`, `resilience`, `release-rollout`, `incident-readiness` and `performance-engineering` skills and the read-only reviewer agent they share. The rules of the whole repository are in the
`AGENTS.md` at its root: this file adds what holds only here.

- `tests/`: unit tests of the bundled scripts. Install PyYAML first: without it some tests fail and others are skipped.
- `evals/`: eval cases for `claude plugin eval`.
- `agents/delivery-reviewer.md`: read-only, and has `Bash` all the same, because it runs the checks of its scope with
  the plugin's own scripts, which the change under review cannot alter.
- `scripts/record_run.py`: writes the execution trace of a skill's own run. The skill calls it at its first
  step and again when it stops, for whatever reason.

```sh
python3 -m unittest discover tests        # from this folder
```
