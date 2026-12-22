---
summary: Describes a .NET project's direct dependencies and checks that versions and package sources are fixed and declared.
---

# supply-chain

Describes a .NET project's direct dependencies (version, source, license, where each is declared) without judging
them, and checks five rules on versions, package sources and the SDK.

## Why

A package restored from an undeclared source, or at a version nobody fixed, enters the build without anyone deciding
it. The checks make both visible in CI, and a new source must cite the decision that accepted it.

## Usage

```text
where do the packages of this project come from?
make CI fail when a package comes from a source we did not declare
```

## Inputs and outputs

- **Settings**: `.sec-skills/supply-chain.md`.
- **Checks**, run in CI from a copy of the script in `.sec-skills/scripts/`: `pinned-versions`; `declared-sources`
  (undeclared sources, sources that cite no decision, missing source mapping); `toolchain` (the SDK in `global.json`).
  Each exits with 0 (no findings), 1 (failed) or 2 (not run). On a pull request, `select --since <base>` says which of
  them the change needs; run every check on a schedule and on the integration branch.
- **Survey**: the direct dependencies, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later.
- A .NET project that declares its packages with `PackageReference`. Run `dotnet restore` first to see licenses.

## Limitations

- It does not scan for known vulnerabilities, produce an SBOM, judge licenses, read transitive dependencies or check CI
  actions and container images. With the lock file setting it checks that the file exists, not what it holds.
- `packages.config`, and sources set in `Directory.Build.props` or `Directory.Build.targets`, are not read.
- It checks that a source cites a decision, not that someone accepted it.
