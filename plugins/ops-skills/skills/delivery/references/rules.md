# Delivery rule catalog

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. An accepted ADR
whose `realizes` lists a rule adopts, specializes or waives it: then the ADR governs, and a review reports the
case under *Waived by the project* instead of as a finding. A proposed ADR waives nothing. The tailoring file
chooses a rule's variant where the *Variants* field names one; a variant is not a waiver.

Severity, on the shared scale plus one extension this plugin declares:

- **critical**: untrusted code can reach secrets or a write token;
- **high**: a defect that lets a broken or unapproved change merge, a token or secret broader than the job needs, or
  outsiders' code on the project's machines;
- **medium**: a defect that a later change turns into a broken merge or an exposure;
- **low**: waste without exposure.

Fields: *Applies to* says where the rule applies and where it does not; *Variants* names the tailoring key of
`.ops-skills/delivery.md` and the values that switch it (`—`: none); *Verified by* says how it is checked: `check
<id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion after
the colon; `tests` are the project's own tests; *Patterns* lists the shared efficiency patterns the rule realizes,
`EFF-1` to `EFF-6` (`—`: none).

Every verification is sized to the change it checks, and the full verification moves, it never disappears: a rule
that lets a change run less names where the rest runs (OPS-D6, OPS-D13, OPS-D15).

## Gates and path map

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-D1 | high | Every blocking check of the pipeline is declared in the tailoring's `gates`, and a change that removes or loosens a gate, a declared protection or a required check carries nothing else. | Repositories whose pipeline blocks merges. Not to repositories with no blocking check. | — | check `gate-guard`, or review: a required check or aggregate job with no gate entry. | — |
| OPS-D2 | medium | The pipeline matches the declared map: every job named in `gates`, `paths` and `branches` exists, and the job of a blocking gate does not continue on error. | Repositories with a tailoring file that declares `gates` or `paths`. | — | check `delivery-map` | — |

## Change scoping and depth of verification

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-D3 | high | Change scoping fails open: an unknown path, an empty or failed diff, an unresolved base, or an event with no recorded base to diff against runs every job. A push and a merge queue entry have none; the scheduled run diffs against its last successful run (OPS-D15). | Pipelines that select jobs by changed paths. Not to pipelines where every change runs everything. | `scoping`: `affected-graph` or `detector` | tests: the detector's unit tests, with the cases in [change-scope.md](change-scope.md); or review: the classifier's fall-through is "everything". | EFF-1 |
| OPS-D4 | high | The aggregate required check lists every job in its dependencies, accepts `skipped` only for jobs the change scoping or a declared deferral left out, and only when the change detection succeeded. | Pipelines with change scoping and an aggregate required check. | — | review: read the aggregate job's `needs` and its condition. | EFF-1 |
| OPS-D5 | medium | A workflow that produces a required check has no workflow-level path filter. | Workflows whose jobs are in `required_checks`. Not to workflows whose checks are not required. | — | review: `paths` or `paths-ignore` under the trigger of such a workflow. | — |
| OPS-D6 | medium | The depth of verification follows the role of the branch, declared in the tailoring's `branches`, and every job a reduced verification skipped or deferred runs later on the full change: in the merge queue, on the integration branch after the merge, or in the scheduled run, and in any case before a promotion (OPS-D13). | Pipelines with change scoping, or with jobs deferred from pull requests. Not to pipelines where every change runs every job. | `branches[].verification`: `full`, `scoped` or `light` (with `deferred` jobs); `safety_net`: `merge-queue`, `integration-branch` or `scheduled-run` | check `delivery-map` for the declared branches and jobs; review: every skipped or deferred job is selected by the safety net's event, and the trigger is present. | EFF-2 |
| OPS-D13 | high | Before a promotion to a pre-production or production branch, and on a change to a maintenance branch, every job runs on the full change and blocks it; a change to documentation alone follows OPS-D14. The tailoring cannot declare a lighter verification for those roles. | Repositories that promote through branches, deploy from a branch or keep a maintenance branch. Not to the others. | — | check `delivery-map` (the declared verification of those roles); review: the pull request or push that promotes runs every job, behind a required check or the aggregate job. | EFF-2 |
| OPS-D14 | low | A change to documentation only runs only the documentation's own checks: the build of the documentation site when the files are among its sources, and checks on their form. It never runs the software's tests or builds. A file a job reads (embedded text, templates, fixtures) is not documentation. | Every pipeline, a single service included. Not to repositories whose documentation is the product's build input throughout. | — | review: the path map, or the docs-only split, has a documentation entry with only documentation jobs; tests: the detector's docs-only case. | EFF-1 |
| OPS-D15 | low | A scheduled run that verifies the repository checks what changed since its last successful run, not the whole repository. With no earlier successful run, or a record that cannot be read, it checks everything; with no change since, it runs nothing. | Pipelines with a scheduled verification run (a nightly). Not to scheduled scans whose purpose is the whole history. | — | review: the run resolves the base from its last successful run and falls back to everything; tests: the detector's case with no base. | EFF-3 |

## Branches, protection and approval

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-D16 | medium | The project has one declared branching model; every long-lived branch is declared with its role, a branch kept only for fixes has the date on which it ends, and no workflow names a branch that is gone. | Repositories where more than one person merges, or with more than one long-lived branch. | `branching.model`: `trunk-based`, `github-flow`, `gitflow` or `other` | check `delivery-map`; review: with no model declared, the workflows and documents disagree on where work goes. | — |
| OPS-D17 | high | Every declared branch changes only through a pull request that passed the required checks; nobody can force-push to it or delete it, and the platform enforces at least what is declared. | Every long-lived branch, those in maintenance included. | — | check `delivery-map` for what is declared; check `branch-protection` for what is enforced; review: with nothing declared, the rules of each long-lived branch, read with `gh api`. | — |
| OPS-D18 | high | The project states who approves; somebody other than the author approves every change, and a commit added after the approval calls for a new one. The people named can do it, and no approval depends on one person alone. | Every declared branch. A project with one maintainer declares no approval, with the reason. | `branches[].protection`: `approvals`, `code_owners` | check `delivery-map` and check `branch-protection`; review: the owners file covers the workflows and the release scripts, and every name in it exists and has write access; no workflow can approve in a person's place. | — |

## Caches

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-D7 | medium | Every cache writer saves only from runs on the integration branch; every run may restore. Writers include the built-in caches of setup actions, image build caches and third-party actions with their own cache. | Pipelines with caches. | — | review: each writer has a branch condition or its saving turned off, per [cache.md](cache.md). | — |

## Security audit

These rules are the audit of [security-audit.md](security-audit.md). The tailoring's `security_policy` decides what
the skill does with a finding (`enforce`, `report`, `ignore`); it never changes a rule's severity. YAML written from
scratch follows OPS-D9 under every policy.

| ID | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-D8 | low | A secret scan on pull requests reads only the commits of the pull request; a full-history scan runs on a schedule or on the integration branch. | Pipelines with a secret scan. | — | review: the scan's range arguments and the checkout depth. | EFF-1 |
| OPS-D9 | high | The token is read-only at workflow level, and each job elevates only the scopes it uses. | Every workflow. | — | check `workflow-attacks`; review: `permissions` at workflow and job level. | — |
| OPS-D10 | critical | A job that holds a secret or a write token never runs what comes from a pull request: its code, fetched in any way, its packages' install scripts, or files in an artifact of its run. | Workflows that run with the repository's own rights on an event of an outsider: `pull_request_target`, `workflow_run`, `issue_comment`, `issues` and the like. | — | check `workflow-attacks`; review: every checkout, fetch and download in such a job, and the steps after it. | — |
| OPS-D11 | critical | Secrets reach only jobs that run trusted code: no `secrets: inherit` from pull request workflows, no secrets in the environment of a job that runs pull request code, deployment secrets behind an environment with required reviewers. | Workflows that use secrets. | — | check `workflow-attacks`; review: every `secrets.` reference with its job and trigger. | — |
| OPS-D12 | medium | Third-party actions are pinned to a full commit SHA. | Every action from outside the platform's own organization. | `pin_platform_actions`: `sha` or `tag` (for the platform's own actions) | check `workflow-attacks`; review: every `uses:` reference. | — |
| OPS-D19 | critical | Text an outsider writes (titles, bodies, comments, branch names, commit messages) is never pasted into a script, nor written to `GITHUB_ENV` or `GITHUB_PATH`: it travels in an environment variable of the step that reads it. | Every workflow and local action, the inputs passed to actions included. | — | check `workflow-attacks`; review: every expression in a `run` or `script`, followed back through inputs and outputs. | — |
| OPS-D20 | critical | A job with a secret or a write token that an outsider's event can start decides on a permission it looks up, or on the author of the pull request; never on the last actor's name, a label alone, or the text of a comment. | Commands in comments, automatic merges, jobs started by a label. | — | check `workflow-attacks`; review: the condition of each such job. | — |
| OPS-D21 | high | Code from outsiders never runs on the project's own runners. | Public repositories, and private ones that accept pull requests from forks. | — | review: every `runs-on` a pull request can reach, expressions included. | — |
| OPS-D22 | critical | An AI agent that reads text from outsiders holds no secret besides the key of its own model, no token that writes, and no tool that runs commands or reaches the network. | Steps that run an agent or send a prompt to a model. | — | review: the prompt's sources, the tokens and the tools allowed. | — |
| OPS-D23 | medium | A run leaves nothing behind that serves an attacker: an uploaded folder does not hold the checkout's token, and a job that releases restores no cache by a loose prefix. | Uploads of artifacts; jobs that publish or deploy. | — | check `workflow-attacks`; review: the paths uploaded, hidden files included, and the caches of release jobs. | — |
