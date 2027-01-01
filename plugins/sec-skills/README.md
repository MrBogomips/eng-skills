---
summary: Claude Code skills and a reviewer agent for technical security decisions - who may call each operation, which personal data is kept, what could go wrong, and where dependencies come from.
---

# sec-skills

A Claude Code plugin for the technical security choices of a software product: access control, data protection,
threat modeling and supply chain, with checks that run in the project's own CI and an independent reviewer agent.

## Why

A capable model finds most access control and personal data defects when asked, but each review has its own sections and
scale, and each setup writes its own checker. What still goes in unseen is a permission nobody tests, a change in who
holds one, a field about people nobody classified, a new way in that the threat model never heard of, or a package from a new
source. These skills give fixed rules and severities, small scripts the project runs in CI without the plugin, reports
that open with what they do not cover, and a reviewer that never sees the author's own assessment.

## Use cases

### Stop an endpoint nobody protected

**Context:** Your service grows, and a new endpoint can go live with no permission on it.

**Action:** Ask that every endpoint say who can call it, and that CI fail when one does not.

**Result:** A permission on each operation, a test in which each permission is refused, and a committed list of who can call what.

### Know which personal data you keep

**Context:** Nobody can say which fields are about people, or when they are deleted.

**Action:** Ask which personal data the service stores, and where it goes.

**Result:** A description of what is stored, sent and deleted, with nothing changed. If you ask for it, a census that CI checks.

### Get a second opinion before a release

**Context:** The code was written with an agent, and the same agent says that it is fine.

**Action:** Ask for a review of the access control, of the personal data or of the threat model.

**Result:** A report from an agent that has not seen the author's assessment, with fixed severities and the lines to correct.

## How

A script checks what can be read from the files, in CI, without the plugin. The reviewer agent judges the rest, such as
whether a test proves what it says. Permissions, retention times, package sources and accepted risks stay with a person:
a rule is waived only by a decision that somebody accepted, and the skill can only propose one.

The check scripts are a copy in your project: they do not follow an update of the plugin until you let the skill copy
them again.

## Included components

| Skill | What it does |
|---|---|
| [`access-control`](skills/access-control/README.md) | Declares who may call each operation, keeps the inventory and the tests, and reviews them |
| [`data-protection`](skills/data-protection/README.md) | Records which personal data is stored, how sensitive it is, how long it stays and where it goes |
| [`threat-modeling`](skills/threat-modeling/README.md) | Keeps in one file where outside data gets in, what could go wrong, what stops it and which risks were accepted |
| [`supply-chain`](skills/supply-chain/README.md) | Checks the packages of a NuGet, Maven or Gradle project: versions, sources and reported vulnerabilities |

## Agents

- [`security-design-reviewer`](agents/security-design-reviewer.md): reviews a project against the rules of
  `access-control`, `data-protection` or `threat-modeling`, independently, read-only, in a fixed report. It does not
  cover `supply-chain`.

It runs on Opus, whatever model your session uses, because a missed finding is costly. It is blue in Claude Code, the
color of the agents that only read files.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install sec-skills@mrbogomips
```

**Standalone skills: no, plugin only.** Every skill but `supply-chain` hands its reviews to the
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
in `.sec-skills/scripts/`, so CI does not need the plugin. A setup creates them; a survey or a review does not. A line of
the project's `AGENTS.md` can move the settings file. The file is committed with the project. The skill's README lists
its settings.

**After an update of the plugin, let the skill copy the scripts of all the skills you use again.** They share a script,
and scripts of different releases answer `not run`.

Every check says how it ended with its exit status:

| Exit status | Printed | Meaning |
|---|---|---|
| 0 | `no findings on the rules verified` | the check ran and found nothing on its own rules |
| 1 | `failed` | at least one finding that no accepted decision waives |
| 2 | `not run: <reason>` | the check verified nothing, for example because the settings file is missing: never read it as clean |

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
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@v0.4.1 filierai-hub check plugin --root .
python3 -m unittest discover -s tests/access_control
python3 -m unittest discover -s tests/data_protection
python3 -m unittest discover -s tests/threat_modeling
python3 -m unittest discover -s tests/supply_chain
```

`PRINCIPLES.md` is a generated copy of the shared principles; regenerate it, never edit it. `filierai.yml` declares the
contract and the skills the plugin provides.

## License

MIT
