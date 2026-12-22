# sec-skills

Technical security decisions. Ships the `access-control` and `supply-chain` skills and the `security-design-reviewer`
agent, which reviews by the catalog of the skill it is given; `data-protection` and `threat-modeling` are planned. The rules of the whole repository are in the `AGENTS.md` at its
root: this file adds what holds only here.

- `tests/<skill>/`: unit tests of a skill's scripts, one folder per skill, run in CI on Python 3.9, the oldest they
  support, and 3.13.
- `skills/*/scripts/sec_common.py` and `sec_source.py`: written to be shared, one identical copy in each skill
  that uses them, because a project copies the scripts of its skills into one folder. Today only `access-control` uses
  them; `supply-chain` still has its own reader. Change every copy; a unit test compares them.
- `evals/fixtures/`: whole small projects, used by the unit tests and by the eval cases.

```sh
python3 -m unittest discover -s tests/access_control   # from this folder, one command per skill
python3 -m unittest discover -s tests/supply_chain
```
