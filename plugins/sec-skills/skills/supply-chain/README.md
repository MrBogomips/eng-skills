---
summary: Describes a .NET project's direct dependencies and checks that versions and package sources are fixed and declared.
---

# supply-chain

Describes a .NET project's direct dependencies (version, source, license, where each is declared) without judging
them, and checks five rules on where packages come from.

## Why

A package restored from an undeclared source, or at a version nobody fixed, enters the build without anyone deciding
it. The checks make both visible in CI, and a new source needs an accepted decision.

## Usage

```text
where do the packages of this project come from?
make CI fail when a package comes from a source we did not declare
```

## Inputs and outputs

- **Settings**: `.sec-skills/supply-chain.md`.
- **Checks**, run in CI from a copy of the script in `.sec-skills/scripts/`: versions fixed in the repository, packages
  restored only from declared sources, a new source backed by an accepted decision, package source mapping with more
  than one source, the SDK version fixed in `global.json`. On a pull request, `select --since <base>` says which of them
  the change needs.
- **Survey**: the direct dependencies, with no findings.

## Requirements

- Python 3.9 or later.
- A .NET project with NuGet packages.

## Limitations

It does not scan for known vulnerabilities, produce an SBOM, judge licenses, read transitive dependencies (except
through lock files) or check CI actions and container images.
