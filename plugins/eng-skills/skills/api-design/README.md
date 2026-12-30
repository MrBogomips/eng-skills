---
summary: Keeps a REST service's OpenAPI contract, and examples of its messages, as committed files checked in CI for drift and breaking changes, and reviews or surveys the API in a fixed report.
---

# api-design

Keeps a REST service's contract as one committed OpenAPI file, generated from the code, and guards it in CI: the file
matches the code, a breaking change needs a new version, and every error body follows one format with listed codes. The
messages it sends to a broker have a contract too: examples that both sides are tested against and that never change
once published. It reviews an API against rules with fixed severities, and surveys an existing one without judging it.

## Why

Without the skill, a capable model sets up the contract and its CI checks well, but leaves error bodies in
several shapes, fails a breaking change even when the version changes, and passes a comparison that could not
run. Asked to review an API, it finds the real problems, but each review has its own sections and scale, with no
rule IDs and no list a script can read, so two reviews cannot be compared. Asked what an API exposes, it answers
without `path:line`, without the commit it read and without saying what it did not read. The skill fixes those
choices, and hands reviews and surveys to an agent that reads the code in a context of its own.

## Use cases

### Stop changes that break clients

- **Context:** a service has clients, and nothing compares its API with what they expect.
- **Action:** ask to set up the contract and its checks.
- **Result:** the contract generated from the code and committed, the checks in CI, and the error bodies outside the one
  format listed with a proposed migration.

### Review before a release

- **Context:** a version of the service is about to go out.
- **Action:** ask to review its API.
- **Result:** a report by a separate agent, with rules, fixed severities and the outcome of each check, and the decisions
  to take. Nothing in the project is changed.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
set up an API contract for this service, and make CI fail when a change breaks clients
review the API of this service before we release it
put the messages between these two services under a contract
what operations does this API expose, and how are errors and versioning handled?
```

Reviews and surveys run in the `api-reviewer` agent, independent of whoever wrote the code.

## Configuration

The settings file is `.eng-skills/api-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives: contract path,
regenerate command, integration branch, version policy, error format, pagination, idempotency. The checks read it too;
waivers live in ADRs. A setup creates it and offers a line for `AGENTS.md`. A review or a survey does not: it works on a
draft outside the project and offers it at the end. The file is committed with the project.

The values are the keys of its YAML front matter. In a setup, a file from an earlier version is rewritten into that form,
with every value kept, by `api_contract.py migrate`, and the project's copy of the script is replaced with the new one. A
review or a survey only offers it.

## Inputs and outputs

- **Settings file**: `.eng-skills/api-design.md`, see [Configuration](#configuration).
- **Contract**: `contract/openapi.json` in the template of the settings file, written by the project's build and committed.
- **Checks**, run in the project's CI from its own copy of the script, by default
  `.eng-skills/api-design/api_contract.py`: `contract-drift`, `contract-compat`,
  `error-format` and `message-contract`. Each exits 0 passed, 1 failed or 2 not run. They run on every pull request
  whose changes can reach the contract, and on every push to the integration branch.
- **Review report**: findings with severity, rule ID, `path:line` and fix, check outcomes, mentoring, strengths,
  waivers, decisions needed, coverage, and a YAML findings block.
- **Message examples**: one JSON file for each form of each message, in `messages_path`
  (`contract/messages` in the template), committed. A new form is a new file; the
  old one is removed, and named in `messages_retired`, when nothing sends or holds it any more.
- **Survey report**: one row per operation the code exposes and per message it sends, every way it builds an error body,
  no findings.
- **Pattern references**: one file per adopted pattern in `pattern_refs`, `docs/patterns` by default, with the code reference and its commit.
- **ADRs**: decisions and waivers, offered to the `adr` skill as proposed.

## Requirements

- A model of Sonnet class or above.
- In the project: Python 3.10 or later for the checks, and `oasdiff` for `contract-compat`, pinned by the
  project in its CI.
- Pattern shapes are given for ASP.NET Core on .NET 10; other stacks follow the contracts of the patterns.

## Limitations

- Only contracts generated from the code: a hand-written contract the code is checked against is not supported
  yet. With it the skill applies the rules by reading and runs none of the three checks of the HTTP contract;
  `message-contract` is not affected.
- Sets up, checks and reviews the contract; designing or changing individual endpoints is not covered yet.
- REST with OpenAPI only, in JSON: no YAML contracts, gRPC or GraphQL.
- Messages in JSON only, by example: no schema registry, Avro or Protobuf. The check compares files; that the code
  produces and reads them is proved by the project's own tests.
- Which parts exchange messages, and with which guarantees, belongs to
  [`integration-design`](../integration-design/README.md).
- Not for gateways and API products, application-layer design or API reference prose.
- Reviews and surveys change nothing in the project; the drift check rebuilds the contract and puts it back.
- The drift check assumes the build writes the same bytes for the same code; the skill verifies it at setup.

## Related skills

- **Pairs with**: [`integration-design`](../integration-design/README.md): decides which parts exchange messages and with
  which guarantees, and leaves their fields to this skill.
- **Pairs with**: [`safe-migration`](../safe-migration/README.md): plans when an old form goes; the checks here say whether a
  change breaks clients.
- **Pairs with**: [`adr`](../adr/README.md): records the decisions and waivers.
- **Alternative**: [`clean-architecture`](../clean-architecture/README.md): for the application layer behind the API.
- **Alternative**: [`technical-writing`](../technical-writing/README.md): for the prose of an API reference.
- **Reviewer**: [`api-reviewer`](../../agents/api-reviewer.md): reviews or surveys the API, read-only.
