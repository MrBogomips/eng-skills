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
- **Result:** seven choices made or declared open, each with its reason and what would reopen it, and a monthly cost
  added up by a script and compared with the limit.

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

The script it leaves in the project runs from its root:

```sh
python3 .ops-skills/scripts/environments.py settings
python3 .ops-skills/scripts/environments.py choices
python3 .ops-skills/scripts/environments.py table
```

## Inputs and outputs

- **Tailoring file**: `.ops-skills/environments.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  services, environments, names of the secrets, choices and costs. A review writes nothing in the project.
- **Checks**, copied into the project. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `settings` | an environment lacks a setting; a secret's value is in the repository; two environments share what they must not; code tests the environment's name |
  | `choices` | a choice is missing or has no reason; the cost has no basis or passes the limit |

- **Decisions**: offered to the project's register, or one document with facts, assumptions and the way there.
- **Review**: findings with rules `OPS-E1` to `OPS-E10`, fixed severities, and a closing block a script can read.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.

## Limitations

- `settings` reads C# and Java, `.env`, JSON, YAML, properties, Compose and plain Kubernetes files. It does not see a
  name built by the code, a Helm template, or what a secret store really holds.
- It recognises a secret by its name, or by the names the project lists.
- Prices are only as good as their source: a line read from a price list says so, with its date; the others are
  estimates.
- It writes no vendor templates and changes nothing in a cloud account.
