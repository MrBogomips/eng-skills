# sec-skills

Claude Code plugin with skills for technical security decisions: access control, data protection, supply chain.

## Status

| Skill | Topic | Status |
|-------|-------|--------|
| `access-control` | authentication, authorization, identity provider | setup, checks, review and survey, ASP.NET Core and Spring |
| `supply-chain` | where the code you run comes from | survey and checks, .NET (NuGet) only |
| `data-protection` | data protection, audit trail | planned |
| `threat-modeling` | trust boundaries, threats, invariants | planned |

### access-control

Makes who may call each operation explicit and keeps it so. Four checks read the source text: every operation declares
a permission or is itself public (SEC-A1), the committed inventory of operations, permissions and roles matches the
code (SEC-A2), every permission has a test in which it is refused (SEC-A4), and is granted to some role (SEC-A5). Four
more rules are for the `security-design-reviewer` agent: one layer for data rules (SEC-A3), identity validated in full
(SEC-A6), data rules applied by every operation with the caller's identity (SEC-A7), and authenticated service calls
(SEC-A8). A survey describes who can call what, without judging.

The project's choices live in `.sec-skills/access-control.md`, the scripts are copied to `.sec-skills/scripts/`, and CI
needs only Python 3.9 or later: no build, no network.

### supply-chain

Describes a .NET project's direct dependencies (version, source, license, where each is declared) without judging
them, and checks five rules: versions fixed in the repository (SEC-S1), packages restored only from declared sources
(SEC-S2), a new source backed by an accepted decision (SEC-S3), package source mapping when there is more than one
source (SEC-S4), and the SDK version fixed in `global.json` (SEC-S5). The project's choices live in
`.sec-skills/supply-chain.md`; the checks run from a copy of the script in `.sec-skills/scripts/`, so CI needs only
Python 3.9 or later.

On a pull request, `select --since <base>` reads the diff and says which checks the change needs: a check runs only
when a file it reads changed (project files, lock files, `global.json`, `nuget.config`, scripts and workflows). The
full run of every check belongs to a scheduled job and to the integration branch.

When `HARNESS_TRACE_DIR` names a folder, the script appends one event per run to `sec-skills.jsonl` there: names,
times and outcome only.

Every report opens with what it does not cover. It does not scan for known vulnerabilities, produce an SBOM, judge
licenses, read transitive dependencies (except through lock files) or check CI actions and container images.

## Scope

The plugin helps decide and verify the technical security choices of a software product. It does not run
penetration tests, handle incidents or guide legal obligations, and it does not guarantee compliance with any
regulation.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install sec-skills@mrbogomips
```

To try it from a checkout, at the repository root:

```sh
claude --plugin-dir plugins/sec-skills
```

## Development

From the plugin's folder:

```sh
claude plugin validate .
pipx run --spec git+https://github.com/MrBogomips/filierai-hub@v0.4.0 filierai-hub check plugin --root .
python3 -m unittest discover -s tests/access_control
python3 -m unittest discover -s tests/supply_chain
```

`PRINCIPLES.md` is a generated copy of the shared principles; regenerate it, never edit it. `filierai.yml`
declares the contract and the skills the plugin provides.

## License

MIT
