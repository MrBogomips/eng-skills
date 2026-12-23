---
checks:
  - id: delivery-map
    run: "python3 .github/scripts/delivery_gates.py map"
    rules: [OPS-D1, OPS-D2, OPS-D6, OPS-D13, OPS-D16, OPS-D17, OPS-D18]
  - id: gate-guard
    run: "python3 .github/scripts/delivery_gates.py guard"
    rules: [OPS-D1]
  - id: branch-protection
    run: "python3 .github/scripts/delivery_gates.py protection --repo OWNER/NAME"
    rules: [OPS-D16, OPS-D17, OPS-D18]
  - id: workflow-attacks
    run: "zizmor --offline --no-progress ."
    rules: [OPS-D9, OPS-D10, OPS-D11, OPS-D12, OPS-D19, OPS-D20, OPS-D23]
---

# Executable checks

Contents: `delivery-map` · `gate-guard` · `branch-protection` · `workflow-attacks`.

The first three checks are subcommands of one script, `scripts/delivery_gates.py`, that the skill copies into the
project at `.github/scripts/delivery_gates.py` when it declares the gates. They read the tailoring file
`.ops-skills/delivery.md` (`--tailoring` for another path) and the workflows under `.github/workflows/`.

The script needs Python 3.9 or later and PyYAML; add `pip install pyyaml` before it when the runner's Python lacks
it.

`delivery-map` and `gate-guard` are cheap: they read the tailoring file and the workflows, never build or test, and run
on every change. `branch-protection` reads the settings of GitHub, which change without a commit: it runs on a schedule.

When `HARNESS_TRACE_DIR` holds the absolute path of a folder, each run appends one event to `ops-skills.jsonl` there:
plugin, version, skill, script, start, duration and outcome.

Exit status: `0` passed, `1` failed, `2` not run (no tailoring file, no workflows, PyYAML missing, a base that cannot
be resolved; for `protection`, no repository named, `gh` missing or refused, a protection it cannot read). The reason
is printed on the last line. A check that did not run is reported as not run, never as passed.

## `delivery-map`

Compares the declared map with the workflows:

- every `gates[].stage`, every `paths[].stages[]` and every `branches[].deferred[]` is the identifier of a job in a
  workflow;
- the job of a blocking gate has no `continue-on-error: true`;
- a pipeline with jobs declares at least one gate;
- every declared branch has a known `role` and `verification`, a `pre-production`, `production` or `maintenance` branch
  is verified `full` (OPS-D13), and only a `light` branch defers jobs (OPS-D6).

With `branching` declared, also:

- the model is known and the branches fit it: one long-lived branch for `trunk-based` and `github-flow`, a development
  and a production branch for `gitflow`, besides those in maintenance (OPS-D16);
- a maintenance branch has an end date, and no pull request or merge queue trigger names a branch that is not declared
  (OPS-D16); a push trigger that does gets a notice;
- every branch declares its protection, and every blocking gate it does not defer runs on pull requests to it
  (OPS-D17); for a workflow that another one calls, a notice;
- a branch with no approval says why, and one that asks for code owners has a `CODEOWNERS` file (OPS-D18).

A maintenance branch runs its own copy of the workflows, the one on that branch: the check prints a notice and does not
read them. Run it on that branch too.

## `gate-guard`

Compares the change with its base: the merge base of `HEAD` and `--base`, by default `origin/$GITHUB_BASE_REF` in a
pull request run, otherwise `origin/HEAD`. A gate is loosened when, from base to head:

- a blocking gate disappears, becomes non-blocking, moves to another job or answers fewer rules;
- the job of a blocking gate disappears from the workflows or starts continuing on error;
- `branching`, or the protection of a declared branch, disappears, or that protection asks for fewer approvals or no
  longer for code owners; with `branching` declared, a required check is dropped.

A loosening alone, with changes only to the tailoring file and the workflows, passes and is printed as a notice for
the reviewer. A loosening together with any other file fails. The checkout must contain the base: `fetch-depth: 0`,
or a fetch of the base branch.

In a workflow, as a job of its own, never as steps of a gated job: a gated job set to continue on error would
carry the guard's failure with it, and a failed build would skip it.

```yaml
delivery-gates:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@<ref>
      with: { fetch-depth: 0 }
    - run: python3 -m pip install pyyaml
    - run: python3 .github/scripts/delivery_gates.py map
    - run: python3 .github/scripts/delivery_gates.py guard
      if: github.event_name == 'pull_request'
```

The job is itself a blocking gate (`{id: delivery-gates, stage: delivery-gates, blocking: true, rules: [OPS-D1,
OPS-D2]}`) and a required check in the branch rules, or a job the aggregate required check needs. The guard cannot
catch a change that deletes its own job, since the head no longer runs it: the required check can, because it then
never reports.

## `branch-protection`

Reads with `gh api` what GitHub enforces on each declared branch, from rulesets and classic protection together, and
fails when it is weaker than the branch's `protection`: no pull request needed, fewer approvals, code owners not asked,
an approval that survives later commits, a required check missing, force pushes or deletion allowed. A branch that does
not exist, or is kept past its `until`, is a finding too.

The settings may be stricter than declared. Who may bypass the rules is not read: the check says so each time. Classic
protection is visible to an administrator only: a branch that relies on it, read by anyone else, is not compared, and
the check is not run (exit 2) rather than failed. The token of a workflow run is enough for rulesets, so a scheduled
check needs the protection written as rulesets.

A branch named by a pattern is compared with the rulesets alone. When they give less than declared, it is reported as
not compared, because classic protection may give the rest. A branch not compared makes the check not run, unless
another one has a finding: then the check fails, and names the first in a notice.

```yaml
name: Branch protection
on:
  schedule: [{cron: "17 6 * * 1"}]
  workflow_dispatch:
permissions:
  contents: read
jobs:
  branch-protection:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@<ref>
      - run: python3 -m pip install pyyaml
      - run: python3 .github/scripts/delivery_gates.py protection
        env:
          GH_TOKEN: ${{ github.token }}
```

On GitHub Enterprise Server `gh` reads the token from `GH_ENTERPRISE_TOKEN` instead of `GH_TOKEN`.

It is not a gate: a setting changed on GitHub would block changes that have nothing to do with it.

## `workflow-attacks`

Runs [zizmor](https://docs.zizmor.sh/), a public scanner of GitHub Actions workflows, when it is installed. It is not
part of this plugin, and nothing installs it without the user's agreement; without it the check is not run, and the
rules are applied by reading. Exit status: `0` nothing found, `11` to `14` findings, anything else not run.

The severity is the rule's, not the scanner's:

| Audit | Rule |
|---|---|
| `template-injection`, `github-env`, `insecure-commands` | OPS-D19 |
| `dangerous-triggers`, `dangerous-checkout` (1.33 prints `unsafe-checkout`) | OPS-D10 |
| `bot-conditions` | OPS-D20 |
| `excessive-permissions`, `github-app` | OPS-D9 |
| `secrets-inherit`, `overprovisioned-secrets`, `unredacted-secrets` | OPS-D11 |
| `unpinned-uses`, `ref-version-mismatch` | OPS-D12 |
| `artipacked`, `cache-poisoning` | OPS-D23 |

An audit not listed is a finding with `—` as its rule when it shows a defect, and is left out when it is a matter of
style. Read the workflow before reporting: `dangerous-triggers` fires on the trigger alone, and is a finding only when
the job runs something from outside; `template-injection` only when an outsider writes the value; `secrets-inherit`
only when a pull request can start the caller; `cache-poisoning` only on a cache OPS-D23 forbids; `artipacked` only
when a later step uploads the folder that holds the token; `unpinned-uses` on the platform's own actions only when
`pin_platform_actions` is `sha`.

A clean run closes no rule: apply every security rule by reading too. Among what it misses: an agent's prompt
(OPS-D22), the project's own runners (OPS-D21), an artifact run after the download (OPS-D10), a command that never
checks who wrote the comment (OPS-D20), and outsiders' text that reaches `GITHUB_ENV` through a variable (OPS-D19).

The project's `zizmor.yml` and ignore comments can hide a finding. A review adds `--no-config --no-ignores`, and reports
an exception the project recorded with its reason as waived.

In CI, run a fixed version (`pipx run zizmor==<version> --offline .`) in a job of its own and declare it as a gate
once the findings already there are closed.
