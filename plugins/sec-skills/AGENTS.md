# sec-skills

Technical security decisions: access control, data protection and supply chain. Ships the `supply-chain` skill;
`access-control` and `data-protection` are planned. The rules of the whole repository are in the `AGENTS.md` at its
root: this file adds what holds only here.

- `tests/supply_chain/`: unit tests of the skill's script, run in CI on Python 3.9, the oldest it supports, and 3.13.

```sh
python3 -m unittest discover -s tests/supply_chain   # from this folder
```
