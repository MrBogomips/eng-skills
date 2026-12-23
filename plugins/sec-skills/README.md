---
summary: Claude Code skills and a reviewer agent for technical security decisions - who may call each operation, which personal data is kept, what could go wrong, and where dependencies come from.
---

# sec-skills

A Claude Code plugin for the technical security choices of a software product: access control, data protection,
threat modeling and supply chain, with checks that run in the project's own CI and an independent reviewer agent.

## Why

A capable model finds most access control and personal data defects when asked, but each review has its own sections and
scale, and each setup writes its own checker. What still goes in unseen is a permission nobody tests, a change in who
holds one, a field about people nobody classified, a new way in the threat model never heard of, or a package from a new
source. These skills give fixed rules and severities, small scripts the project runs in CI without the plugin, reports
that open with what they do not cover, and a reviewer that never sees the author's own assessment.

## Included components

- [`access-control`](skills/access-control/README.md): who may call each operation, declared, inventoried, tested and
  reviewed.
- [`data-protection`](skills/data-protection/README.md): which personal data is stored, how sensitive it is, how long it
  stays and where it goes.
- [`threat-modeling`](skills/threat-modeling/README.md): where outside data gets in, what could go wrong, what stops it
  and which risks were accepted, in one file reviewers read.
- [`supply-chain`](skills/supply-chain/README.md): which packages a NuGet, Maven or Gradle project uses, from which
  sources, whether versions are fixed, and what the project's vulnerability tool reports.

## Agents

- `security-design-reviewer`: reviews a project against the rules of `access-control`, `data-protection` or
  `threat-modeling`, independently, read-only, in a fixed report.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install sec-skills@mrbogomips
```

Install the whole plugin: every skill but `supply-chain` hands its reviews to the
`security-design-reviewer` agent.

## Quick start

```text
which operations does this service expose, and who can call each one?
```

You get one row per operation, with its `path:line`, the permission it asks for and the roles that hold it, after a
section on what the survey does not cover. Nothing in the project changes.

## Requirements

- Python 3.9 or later for the bundled scripts (standard library only) and, in a git checkout, git. They use no network
  of their own; a tool or a test you name in the settings may.
- A model of Sonnet class or above.
- `access-control` reads .NET and Spring projects, `supply-chain` NuGet, Maven and Gradle ones; `threat-modeling` works
  on any stack, and `data-protection` on any data layer with a test you adapt. Each skill's README says more.

## Configuration

Each skill keeps its settings in `.sec-skills/<skill>.md` at the project root, in the YAML front matter, and its scripts
in `.sec-skills/scripts/`, so CI does not need the plugin. A line of the project's `AGENTS.md` can move the settings.
The skills share a script: after an update of the plugin, let the skill copy the scripts of all of them again, because
scripts of different releases answer `not run`.

When the environment variable `HARNESS_TRACE_DIR` names an absolute folder, the scripts append one line per run to
`sec-skills.jsonl` in it: names, times and outcome, nothing from the project. Without it they write no trace.

## Limitations

The plugin helps decide and verify technical choices. It runs no penetration tests and has no vulnerability data of its
own: it relies on the tool a project chooses or, asked once, on a public database. It does not handle incidents or guide
legal obligations, and it does not guarantee compliance with any regulation. No report says that a
project is secure: it says which rules were verified and what was found.

## Development

From the plugin's folder:

```sh
claude --plugin-dir .
claude plugin validate . --strict
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@v0.4.0 filierai-hub check plugin --root .
python3 -m unittest discover -s tests/access_control
python3 -m unittest discover -s tests/data_protection
python3 -m unittest discover -s tests/threat_modeling
python3 -m unittest discover -s tests/supply_chain
```

`PRINCIPLES.md` is a generated copy of the shared principles; regenerate it, never edit it. `filierai.yml` declares the
contract and the skills the plugin provides.

## License

MIT
