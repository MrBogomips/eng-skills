# ops-skills

Platform and operations work: delivery pipelines, observability, environments and resilience. Ships the `delivery`
skill and its read-only reviewer agent; observability, environments and resilience follow. The rules of the whole
repository are in the `AGENTS.md` at its root: this file adds what holds only here.

- `tests/`: unit tests of the bundled scripts; the gate checks need PyYAML.
- `evals/`: eval cases for `claude plugin eval`.

```sh
python3 -m unittest discover tests        # from this folder
```
