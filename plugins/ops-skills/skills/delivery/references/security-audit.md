# Security audit of the pipeline

Contents: Policy levels · Checks · What the platform blocks by itself.

The audit covers the workflows, not the application code. What happens to each finding depends on the project's
`Security policy` (see [configuration.md](configuration.md)).

## Policy levels

| Policy | Audit | Findings | Workflow changes |
|---|---|---|---|
| `enforce` | yes | listed in the proposal with the fix | the fixes are part of the design and of the YAML |
| `report` | yes | listed in the proposal: location (`file:line`), risk, severity, fix | none for security: the efficiency changes are made, the security configuration stays as it is |
| `ignore` | no | none | none for security; existing hardening (pins, permissions) is kept, never removed to simplify |

The policy governs findings in existing workflows. YAML the skill writes from scratch uses least-privilege defaults
(read-only token at workflow level, secrets only in trusted jobs) under every policy.

Whatever the policy:

- **A public repository is flagged** to the human in the proposal, with the findings that weigh more there (fork pull
  requests, `pull_request_target`). Under `ignore`, the flag says that no audit ran and asks whether the policy
  still fits.
- **The secret scan is scoped** to the pull request's commits (below): it is an efficiency rule too.
- An efficiency change that needs a permission (a path filter that reads the pull request's files) adds exactly that
  permission to the job that needs it.

Each check is a rule of [rules.md](rules.md), and a finding takes that rule's severity: **critical** when untrusted
code can reach secrets or a write token (OPS-D10, OPS-D11, OPS-D19, OPS-D20, OPS-D22); **high** when a write token is
broader than the job needs or outsiders reach the project's machines (OPS-D9, OPS-D21); **medium** for supply-chain
exposure and for what a run leaves behind (OPS-D12, OPS-D23); **low** for waste without exposure (OPS-D8).

Run the check `workflow-attacks` first when the scanner is there ([checks.md](checks.md)), then read for what it does
not see. For each finding say who can start it and what they get. In a public repository, unless its settings limit it,
anyone with an account can open an issue, comment, or send a pull request; in a private one, only people with access.
What the files cannot show, such as whether an outsider's run needs approval or what a secret opens, goes under
"Decisions needed" as a question.

## Checks

### 1. Token permissions (OPS-D9)

Look for: no `permissions:` key (the default token may have write scopes), `permissions: write-all`, or write scopes
at workflow level that only one job needs.

Fix: `permissions: contents: read` (or `{}`) at workflow level, and each job elevates only what it uses
(`packages: write` for the job that publishes an image, `pull-requests: write` for the job that comments). With
`permissions: {}` the token has no scope at all: every job that checks out the repository must grant
`contents: read` again, or the checkout fails on a private repository.

### 2. A privileged job that runs a pull request's code (OPS-D10)

Look for: a workflow triggered by `pull_request_target`, `workflow_run` or `issue_comment` that gets the pull
request's code (`ref:` set to the head SHA or head ref, `gh pr checkout`, a fetch of the pull request ref, or an
artifact its run uploaded) and then builds, installs or runs anything from it. The job runs with the base repository's
secrets and a write token, on code the pull request author controls. Critical.

Fix: build and test pull request code under `pull_request`, which gets no secrets from forks and a read-only token.
Keep `pull_request_target` only for jobs that never check out or execute pull request code (labelling, comments); a
public repository also needs an Actions policy that allows the event. A job that needs both untrusted output and a
secret splits in two: the untrusted part under `pull_request` uploads an artifact, the trusted part under
`workflow_run` reads it as data, never as code.

### 3. Secrets reaching fork pull requests (OPS-D11)

Look for: secrets passed to steps that run pull request code through `pull_request_target`, `workflow_run`, or a
reusable workflow called with `secrets: inherit` from a pull-request-triggered workflow; secrets written to the
environment of a whole job that runs pull request code; environments with secrets and no required reviewers used
from pull request workflows.

Fix: secrets only in jobs that run trusted code (integration branch, tags, approved environments); pass named secrets
to reusable workflows instead of `inherit`; put deployment secrets in an environment with required reviewers.

### 4. Unpinned third-party actions (OPS-D12)

Look for: actions from outside the platform's own organisation referenced by a tag or branch (`@main`, `@v3`). A tag
can be moved to different code.

Fix: pin to a full commit SHA, with the version in a comment, and let the dependency update tool keep the pins
current. Whether the platform's own actions are pinned too is the project's call: the tailoring's
`pin_platform_actions` key.

### 5. Secret scan scope (OPS-D8)

Look for: a secret scan on pull requests that walks the whole history, or a scan that a shallow checkout limits to the
last commit.

Fix: on pull requests, scan the commits between the base and the head of the pull request (with a checkout deep
enough to contain both); keep a full-history scan, if any, on a schedule or on the integration branch. Mechanism:
[github-actions.md](github-actions.md).

### 6. Outsiders' text that becomes code (OPS-D19)

Look for: `${{ }}` with a title, body, comment, branch name or commit message inside `run:` or a script input; the same
text handed on through an input, an output or a local action that pastes it; a write of it to `GITHUB_ENV` or
`GITHUB_PATH`, which later steps obey.

Fix: `env: TITLE: ${{ … }}` on the step that needs it, and `"$TITLE"` in the script. Nothing from outside goes into the
environment file.

### 7. Who may start a privileged job (OPS-D20)

Look for: commands in comments with no look at who wrote them; `github.actor` compared with a bot's name, when an
outsider can make the bot the last to act on their pull request; a label that approves code which can change after it.

Fix: ask the platform for the commenter's permission on the repository, or test the pull request's author and that it
does not come from a fork; act on the commit that was read, by its SHA. This decides who starts the job; it does not
make a pull request's code safe to run there (OPS-D10).

### 8. The project's own runners (OPS-D21)

Look for: `self-hosted` or a label of the project in a workflow that a pull request from a fork starts, also behind an
expression or a matrix.

Fix: the platform's runners for those events. Changing the line is not enough, because a pull request brings its own
workflow file: take the runner away from the repository, or restrict it in the runner group's settings.

### 9. Agents that read what outsiders write (OPS-D22)

Look for: a step whose prompt holds text from outsiders and whose agent has a token that writes, a secret beyond its
model's key, or a tool that acts outside the prompt. The text can give the agent orders.

Fix: the read token, the model's key, and no tool that runs commands or reaches the network. The agent's answer is an
output that another job, with no model in it, checks and posts. A run that needs more is started by a person with write
access.

### 10. What a run leaves behind (OPS-D23)

Look for: an upload that includes the checkout's token, which `actions/checkout` keeps in `.git` before v6 and under
`$RUNNER_TEMP` from v6, unless `persist-credentials: false`; a release job that restores a cache by a prefix.

Fix: upload only the built files; build a release from a clean install, or from a cache restored by its exact key.

## What the platform blocks by itself

GitHub narrowed some of these ways in during 2026. They lower the odds; they close no finding, because a setting, a
pinned older version or another server brings them back.

- Since June, runs started by events such as `pull_request_target`, `issue_comment` and `workflow_run` get a read-only
  cache on the default branch, unless the workflow declares a `cache-mode` that writes.
- Since June, and since July for the supported older majors when referenced by their moving tag, `actions/checkout`
  refuses the code of a fork under `pull_request_target` and `workflow_run`, unless `allow-unsafe-pr-checkout: true`.
  `issue_comment`, a fetch with `git` or `gh`, and downloaded artifacts are not covered.
- Since 2 December, `pull_request_target` does not run in public repositories unless an Actions policy allows it.
  Private and internal repositories and GitHub Enterprise Server are not affected.

Say in the finding when one of them probably stops the attack today.
