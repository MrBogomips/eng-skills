---
summary: Claude Code skills for platform and operations work - pipelines and branches, observability, environments, resilience, rollout, incidents, performance - each checked against what the project declared.
---

# ops-skills

A Claude Code plugin for platform and operations work: how changes are built, approved and promoted, what the running
services show, where they run and what it costs, what happens when something fails, how a new version reaches its users,
what whoever is woken by an alarm finds, and how fast the system has to be. Each skill records the project's decisions
in one file and brings checks that compare the repository with it.

## Why

Asked to set up a pipeline, service objectives or backups, a model does it well, but records the decisions in a
different place and form each time. Nobody notices later that a protection was never switched on, that a new service has
no time limit, that no copy was ever restored, or that nobody tried the rollback. These skills keep the decisions in one
place, in a form a script can read, and check them in CI. Reviews follow fixed rules with fixed severities, so two
reviews can be compared.

## Use cases

### Know whether outsiders can get in

**Context:** The repository is public, and its workflows hold tokens.

**Action:** Ask whether someone from outside can attack you through them.

**Result:** Findings with a fixed severity, the place and the correction. Nothing in the project changes.

### Prevent the next outage

**Context:** A service the system calls was down, and everything stopped with it.

**Action:** Ask to make sure it does not happen again.

**Result:** The code repaired and tested against a slow or failing dependency, and a record of what happens when each of
the others stops.

### Put a risky version out

**Context:** The next version changes something everyone uses, and a past release stopped the service.

**Action:** Ask to decide how it gets out.

**Result:** Scripts that go in steps and stop on a failure, a plan, and a check that fails until a person has tried the
way back.

## How

Every skill works in the same way. You ask for a change, a review or a description:

- **A change** records the choices in the skill's settings file, does the work and copies a check script into the
  project, where it runs without the plugin. `performance-engineering` copies its script only when the project has no
  measuring tool, and `environments` only when a setting, a secret or an environment changes.
- **A review** goes to a separate agent, which applies fixed rules with fixed severities and writes nothing in the
  project.
- **A description** says how things are, with `path:line`, and does not judge.

Some checks fail on purpose until a person has done something no script can do, such as restoring a real copy, trying
the rollback or sending a test page.

## Included components

| Skill | What it does |
|---|---|
| [`delivery`](skills/delivery/README.md) | CI/CD pipelines, branches and approvals, and the ways an outsider can attack the workflows |
| [`observability`](skills/observability/README.md) | Logs, requests that can be followed across services, metrics and service objectives |
| [`environments`](skills/environments/README.md) | Where the system runs, what it costs and the settings each environment gives the services |
| [`resilience`](skills/resilience/README.md) | What happens when a dependency stops, and how data is copied, restored and deleted |
| [`release-rollout`](skills/release-rollout/README.md) | Who gets a new version first, what stops it, how it is taken back, and which feature flags exist and until when |
| [`incident-readiness`](skills/incident-readiness/README.md) | The runbook of every alarm that wakes someone, when it was last tried, and what was promised after an incident |
| [`performance-engineering`](skills/performance-engineering/README.md) | How fast each thing has to be, measured under a realistic load, and whether a difference is a slowdown or only noise |

## Agents

- [`delivery-reviewer`](agents/delivery-reviewer.md): reviews one of the seven subjects independently, read-only, in a
  fixed report.

It runs on the model your session uses, or on the one you set for subagents with `CLAUDE_CODE_SUBAGENT_MODEL`. It is yellow
in Claude Code, the color of the agents that read files and run commands.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install ops-skills@mrbogomips
```

**Standalone skills: no, plugin only.** The seven skills hand their reviews to `delivery-reviewer`.

## Quick start

```text
how do we branch today, what is protected and who approves?
```

You get a description of the branches, what runs on each, and the protections and approvals that could be read, with
nothing changed in the repository.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later, and PyYAML for the checks.
- For `delivery`, the GitHub CLI `gh`, signed in, to measure runs and compare protections; its README says what works
  without it.

## Configuration

Each skill keeps its settings in `.ops-skills/<skill>.md` at the project root, in the YAML front matter. The skill
creates the file when it designs or changes something and there is none. A review does not create it, and neither does a
description: those of `delivery` and `observability` may propose it, and write it only if you agree. The file is
committed with the project. The skill's README lists its keys.

## Limitations

- The skills prepare and a person acts: they do not release, restore a real copy, page anyone or change the settings on
  GitHub or in a cloud account.
- The checks compare the repository with what was declared. Whether the running system does the same is for the review,
  the tests and the trials.
- The checks that read service code know C# and Java. The search for feature flags reads sixteen languages. For the
  rest, each skill's README says what is listed by hand.
- The measures and checks of `delivery` work on GitHub only.
- No skill handles an incident in progress, or finds why one pipeline run failed.

## Conformance

The plugin declares its interface in `filierai.yml` and carries `PRINCIPLES.md`, a copy generated by `filierai-hub`.
The CI runs the `filierai-hub` plugin checks on every push to `main` and on every pull request to `main` that touches
this plugin or a shared file. They include the check that the plugin works on its own, and the check of the execution
traces the bundled scripts write. To run the plugin checks locally, from the plugin's folder:

```sh
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@v0.4.1 filierai-hub check plugin --root .
```

## Execution traces

When the environment variable `HARNESS_TRACE_DIR` holds the absolute path of a folder, the bundled scripts append one
event per run to `ops-skills.jsonl` in it: plugin, version, skill, script, start, duration and outcome, and nothing
from the project. Each skill adds an event for its own run, with its mode, such as `review`, instead of the script.
With the variable unset, or set to a relative path, nothing is written.

## License

MIT
