---
summary: Designs, speeds up, describes and reviews CI/CD pipelines, GitHub Actions first; settles branches, protections and approvals; finds the ways an outsider can attack the workflows.
---

# delivery

Designs, speeds up, describes and reviews CI/CD pipelines, GitHub Actions first. It also settles which branches live,
what protects them and who approves, and finds the ways an outsider can attack the workflows. What was decided goes in a
file, and checks compare the pipeline and the settings on GitHub with it.

## Why

A quick rewrite makes a pipeline look faster: a path filter runs nothing for a folder nobody listed, and nobody measured
before or after. This skill measures the real runs first, and says where the full verification still happens.

What was decided also stops being true without anyone noticing. A check is switched off in the very change it would
have stopped; the policy says two people read every change, and the setting was never applied. Here both are declared,
and a check says when they no longer hold. In a public repository a comment or an issue can be enough to reach a
token: the review looks for the known ways in, one rule each.

## Use cases

### Make the pipeline faster or cheaper

- **Context:** every job runs on every change, or the minutes run out.
- **Action:** ask to speed it up, or to set up CI/CD from scratch.
- **Result:** a proposal with what the last runs measured, the trade-offs and the gain; the workflows once you approve.

### Decide branches and approvals

- **Context:** fixes get lost between branches, or a change nobody read reached production.
- **Action:** ask how to branch, what to protect and who approves.
- **Result:** the policy on record, a page for contributors, the workflows in line, and the steps for whoever can change
  the settings on GitHub.

### Know whether outsiders can get in

- **Context:** the repository is public, and workflows hold tokens.
- **Action:** ask whether someone from outside can attack you through them.
- **Result:** findings with a fixed severity, the place and the correction.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
We spend too many GitHub Actions minutes on this repo.
How should we organise our branches, and who has to approve?
Can someone from outside attack us through our workflows?
How do we branch today, and what is protected?
```

For a design or a decision on branches, the skill creates its settings file when there is none, then waits for your
approval before changing anything else, except for a fix confined to one file. When it cannot ask you, it goes on and
marks each open choice as an assumption. A review or a description does not create the file.

The skill copies its checks into the project. Run them from the project's root, with `--tailoring <path>` if the
settings file is not in the default place:

```sh
python3 .github/scripts/delivery_gates.py map
python3 .github/scripts/delivery_gates.py guard --base origin/main
python3 .github/scripts/delivery_gates.py protection --repo OWNER/NAME
```

## Configuration

The keys are in the YAML front matter of `.ops-skills/delivery.md`, or of the path the project's `AGENTS.md` /
`CLAUDE.md` gives. A design or a decision on branches creates the file, fills what the repository shows and asks once
for the rest. A review does not; a description may propose it, and writes it only if you agree. The file is committed
with the project. A key with no known value is left out. [Every key in detail](references/configuration.md).

| Key | What it sets | When missing |
|---|---|---|
| `security_policy` | what a design does with a security finding: `enforce` fixes it, `report` lists it, `ignore` does not look for it; a review reports them under every value | `report` |
| `cost_context`, `visibility` | how much billed minutes weigh | read from the repository, or an assumption that is declared |
| `required_checks` | the checks a merge needs | read from GitHub |
| `platforms`, `integration_branch` | where the pipeline runs, and which branch pull requests target | read from the repository |
| `scoping`, `safety_net` | how jobs are chosen by changed path, and where the ones left out still run | every change runs everything |
| `branches` | role, depth of verification and protection of each branch | one integration branch |
| `branching` | the branching model | the model is not checked, nor whether every branch declares a protection; what is declared still is |
| `gates`, `paths` | the blocking checks, and the path map | no gates: `map` fails; no paths: every change runs everything |
| `pin_platform_actions` | how the platform's own actions are pinned: `sha` or `tag` | as the workflows do |

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
scripts adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/delivery.md`, written by the skill, see [Configuration](#configuration).
- **CI jobs of other skills**: `observability`, `environments`, `resilience` and `release-rollout` declare the jobs of
  their checks among the `gates` of this settings file.
- **Workflows**: files under `.github/workflows/`, with a change detector when the repository needs one.
- **Check script**: `.github/scripts/delivery_gates.py`, copied by the skill when it declares the gates.
- **Branch policy**: the contributing guide, or a page for contributors when there is none, and the steps to change the
  settings on GitHub.
- **[Checks](references/checks.md)**. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `map` (`delivery-map`) | the declared gates, paths and branches do not match the workflows |
  | `guard` (`gate-guard`) | a change loosens a gate or a protection and touches more than the settings file and the workflows |
  | `protection` (`branch-protection`) | GitHub enforces less than declared on a branch; run it on a schedule |

- **Measures**: a report on the recent runs, to compare before and after.
- **Review**: findings with [rules](references/rules.md) `OPS-D1` to `OPS-D23`, and a closing block a script can read.
  It reads the whole pipeline, not only the last change, and writes nothing.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later, and PyYAML for the checks.
- The GitHub CLI `gh`, signed in, to measure runs and compare protections. Without it the gains are
  estimates and protections are not compared.
- Optional: [`zizmor`](https://docs.zizmor.sh/), a public scanner of workflows. Without it attacks are looked for by
  reading alone.

## Limitations

- Measures and checks work on GitHub only. Elsewhere the rules apply by reading, and every gain is an estimate.
- No protection is in force until a person applies it: the skill does not change settings on GitHub.
- `guard` sees a gate or a protection removed or loosened, not a job emptied of its steps nor a branch given a lighter
  `verification`. It protects only if it is a required check itself.
- `protection` does not read who may bypass a ruleset, and only an administrator can read a branch's classic protection.
- It does not diagnose why one run failed, and does not review the security of application code.

## Related skills

- **Pairs with**: [`release-rollout`](../release-rollout/README.md): decides who gets the version first, what stops it and how it is taken back.
- **Pairs with**: [`environments`](../environments/README.md): decides where the system runs and what each environment gives it.
- **Pairs with**: [`observability`](../observability/README.md): decides what the running services log and measure.
- **Pairs with**: [`resilience`](../resilience/README.md): decides what happens when something fails, and how data is copied.
- **Pairs with**: [`performance-engineering`](../performance-engineering/README.md): makes the system faster; a slow pipeline is handled here.
- **Pairs with**: [`codebase-conventions`](../../../eng-skills/skills/codebase-conventions/README.md), of `eng-skills`: writes the conventions of the code, and leaves the jobs of CI to this skill.
- **Earlier form**: [`cicd-pipelines`](../../../eng-skills/skills/cicd-pipelines/README.md): the same method in `eng-skills`. Use `delivery`: when it has no settings file, a design or a decision on branches copies the settings from `.eng-skills/cicd-pipelines.md` and keeps that file.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews the pipeline, the branches and the ways in for an outsider, read-only.
