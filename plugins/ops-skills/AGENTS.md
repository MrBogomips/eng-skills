# ops-skills

Platform and operations work: delivery pipelines, observability, environments and resilience. Ships the `delivery`
and `observability` skills and the read-only reviewer agent they share; environments and resilience follow. The rules of the whole
repository are in the `AGENTS.md` at its root: this file adds what holds only here.

- `tests/`: unit tests of the bundled scripts; the gate checks need PyYAML.
- `evals/`: eval cases for `claude plugin eval`.
- `scripts/record_run.py`: writes the execution trace of a skill's own run. Every skill calls it at its first and last
  step.

```sh
python3 -m unittest discover tests        # from this folder
```
