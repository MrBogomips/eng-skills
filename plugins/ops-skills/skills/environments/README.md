---
summary: Decides where a system runs and what it costs, and checks that every environment gives the services the settings they read, without secrets in the repository or data shared with production.
---

# environments

Settles the platform choices of a project, with their monthly cost, and leaves checks that compare what the code reads
with what each environment gives. It can also review what is there against fixed rules, or describe it without judging.

## Why

A setting is added, works on staging, and production never gets it: the service falls back on a default nobody meant,
or fails at the first request that needs it. Staging still points at production's database. The hosting was chosen, but
nobody noticed that the gateway and the broker never were. This skill writes the environments and the choices down in
a file, and a script compares them with the code and the settings files.

## Use cases

### Choose where to run

- **Context:** a system on two servers has outgrown them, and there is a budget.
- **Action:** ask where and how it should run.
- **Result:** seven choices, each proposed with its reason and what would reopen it, or left open with what would
  settle it, and a monthly cost added up by a script and compared with the limit. They stay proposed until a person
  accepts them.

### Add a setting

- **Context:** a feature needs a value that differs between environments.
- **Action:** ask for the feature.
- **Result:** the value given in every environment, a service that stops at start without it, and a check that fails
  when an environment lacks it.

### See what each environment gets

- **Context:** a system is inherited, and nobody knows where its settings come from.
- **Action:** ask what the environments are and where each setting comes from.
- **Result:** a table of settings by environment, with `path:line`, and no value of a secret.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Where should we run this, and what will it cost a month?
Add a setting for the maximum order size, different in each environment.
Review how this system is configured and deployed.
What environments do we have, and where does each setting come from?
```

When you add or change a setting, a secret or an environment, the skill copies its scripts into the project. Run them
from the project's root, with `--tailoring <path>` if the settings file is not in the default place:

```sh
python3 .ops-skills/scripts/environments.py settings
python3 .ops-skills/scripts/environments.py choices
python3 .ops-skills/scripts/environments.py table
```

## Configuration

The keys are in the YAML front matter of `.ops-skills/environments.md`, or of the path the project's `AGENTS.md` /
`CLAUDE.md` gives. The skill creates the file when it settles a choice or a cost, changes a setting, a secret or an
environment, or writes infrastructure code. It writes what the repository shows and names what you have to confirm. A
review, a comparison or a description does not create it. The file is committed with the project.

| Key | What it sets |
|---|---|
| `services` | each service, its folder and stack; `reads` lists the settings of a stack the check does not read |
| `environments` | each environment, the files and the store that give its settings; `production: true` marks the one users are on |
| `secrets` | the names of the settings that hold secrets, never their values |
| `isolated` | the settings that must not lead another environment where they lead production. `settings` does not run without it; write `[]` when nothing has to be kept apart |
| `optional` | the settings a service works without |
| `known` | findings that were there already: printed, but only new ones fail |
| `choices` | the seven platform choices, each with its reason and what would reopen it, or `open` |
| `costs` | the currency, the monthly limit and one line per item and environment |

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
scripts adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/environments.md`, written by the skill, see [Configuration](#configuration).
- **Changes**: the code that reads settings, the files that give them, and infrastructure code when you ask for it.
- **Check scripts**: `.ops-skills/scripts/environments.py` and `.ops-skills/scripts/settings_sources.py`, copied by the
  skill. In CI, when the project has `.ops-skills/delivery.md`, the new jobs are declared there, among its `gates`.
- **Checks**: exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `settings` | an environment lacks a setting; a setting has its only value in the code; a secret's value is in a settings file or a Terraform variable; an environment shares with production what it must not; code tests the environment's name |
  | `choices` | a choice is missing or incomplete; an environment has no cost; a cost has no basis, or a price no source and date; the total passes the limit |

- **Decisions**: offered to the project's register. Without one, a document with facts, assumptions and the way there,
  where the project keeps its documents, or in `.ops-skills/environments-plan.md` when it has no such place.
- **Review**: findings with rules `OPS-E1` to `OPS-E10`, fixed severities, and a closing block a script can read. It
  writes nothing in the project.
- **Survey**: a report in a fixed shape. Its settings table comes from the `table` command, which does not fail when a
  setting is missing.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.

## Limitations

- `settings` reads settings from C# and Java code, and values from `.env`, JSON, YAML, properties, Compose and plain
  Kubernetes files. For a service on another stack, the project lists the settings it needs; without the list the
  check does not run. It does not see a name built by the code, a Helm template, or what a secret store really holds.
- It looks for secrets in those files and in the values of Terraform variables, not in source code, Dockerfiles or
  other infrastructure code. It recognises them by name, by the names the project lists, or by credentials inside an
  address or a connection string.
- Prices are only as good as their source: a line from an invoice or a price list names it, with the date; any other
  is an estimate.
- It writes no vendor templates and changes nothing in a cloud account.

## Related skills

- **Pairs with**: [`delivery`](../delivery/README.md): builds and promotes what runs in these environments, and guards the pipeline's own secrets.
- **Pairs with**: [`observability`](../observability/README.md): decides what the services log and measure.
- **Pairs with**: [`resilience`](../resilience/README.md): decides what happens when a dependency stops, and how data is copied.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): records the choices as decisions, when `eng-skills` is installed.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews settings, secrets and platform choices, read-only.
