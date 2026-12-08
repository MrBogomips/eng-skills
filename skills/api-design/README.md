---
summary: Keeps a REST service's OpenAPI contract as a committed file generated from the code, with checks in CI for drift, breaking changes and the error format, and reviews or surveys the API in a fixed report.
---

# api-design

Keeps the contract of a REST service as one committed OpenAPI file, generated from the code, and guards it in
CI: the file must match what the code exposes, a breaking change against the integration branch needs a new
version, and every error body follows one format with codes listed in the contract. It reviews an API against
rules with fixed severities, and surveys what an existing API exposes without judging it.

## Why

{Filled from the gate runs in `drafts/api-design-baseline.md`.}

## Usage

Ask in your own words; Claude Code picks the skill:

```text
set up an API contract for this service, and make CI fail when a change breaks clients
review the API of this service before we release it
what operations does this API expose, and how are errors and versioning handled?
```

On first use it creates the project's tailoring file and offers a line for `AGENTS.md`. Reviews and surveys
run in the `api-reviewer` agent, independent of whoever wrote the code.

## Inputs and outputs

- **Tailoring file**: `.eng-skills/api-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  where the contract lives (`contract_path`, the file consumers generate their types and mocks from), the
  command that regenerates it, the integration branch, the version policy, the error format, pagination and
  idempotency. Its `api-config` block is read by the checks too. Waivers live in ADRs, not here.
- **Checks**, run in the project's CI from its own copy of `api_contract.py`: `contract-drift`,
  `contract-compat` and `error-format`. Each exits 0 passed, 1 failed or 2 not run, and ends with a findings
  block a script can read.
- **Review report**: a findings table with severity, rule ID, `path:line` and fix; the check outcomes; a
  mentoring note per finding; strengths; waivers by accepted ADRs; decisions needed; coverage; and the same
  findings as a YAML block.
- **Survey report**: the contract's source, version, error format, pagination and checks; one row per operation
  the code exposes, in the contract or not; every way the code builds an error body; no findings or severities.
- **Pattern references**: one file per adopted pattern in the tailoring's `pattern_refs_dir`, with the code
  reference and its commit.
- **ADRs**: decisions and waivers, offered to the `adr` skill as proposed.

## Requirements

- A model of Sonnet class or above.
- In the project: Python 3.10 or later for the checks, and `oasdiff` for `contract-compat`, pinned by the
  project in its CI.
- Pattern shapes are given for ASP.NET Core on .NET 10; other stacks follow the contracts of the patterns.

## Limitations

- Only contracts generated from the code: a hand-written contract the code is checked against is not supported
  yet, and with it the skill applies the rules by reading and runs no check.
- REST with OpenAPI only: no gRPC, GraphQL or message contracts.
- Not for gateways and API products, application-layer design (`clean-architecture`) or API reference prose
  (`technical-writing`).
- The drift check assumes the build writes the same bytes for the same code; the skill verifies it at setup.
