# Configuration

The project's tailoring file is `.eng-skills/cicd-pipelines.md` at its root, committed with the project, or the path
its `AGENTS.md` / `CLAUDE.md` gives. On first use the skill creates it from `assets/cicd-pipelines.md`, fills what the
repository shows, asks for the rest and tells the user. Only keys with a known value are written; the others are
left out, never written as a `{...}` placeholder. It holds only what the repository cannot tell: the path map,
job list and triggers live in the workflows, never here.

## Keys

One bullet per key, `- Key: value`. Unknown keys are ignored.

| Key | Values | Read from the repository first | Used for |
|---|---|---|---|
| `Security policy` | `enforce`, `report`, `ignore` | nothing: it is the project's choice | what the audit does with each finding ([security-audit.md](security-audit.md)) |
| `Cost context` | free text | the visibility and the runner labels in the workflows (hosted or self-hosted) | how much billed minutes weigh against feedback time |
| `Required checks` | check names, comma separated | `gh api repos/OWNER/NAME/rules/branches/<branch>` and, with admin rights, `gh api repos/OWNER/NAME/branches/<branch>/protection` | the check names the redesigned pipeline must keep producing |
| `Platforms` | platform names | the CI folders present (`.github/workflows/`, `azure-pipelines.yml`, `.gitlab-ci.yml`, …) | which mechanisms apply |
| `Visibility` | `public`, `private`, `internal` | `gh repo view --json visibility` | the public-repository flag; record it only when `gh` cannot read it |

### Security policy

- `enforce`: the security fixes are part of the design.
- `report`: findings go into the proposal; the security configuration is left as it is.
- `ignore`: no audit. For contexts where the pipeline's security is handled elsewhere or does not matter.

With no recorded policy, ask once, offering to record the answer. With no answer, use `report` and say so in the
proposal; the fallback is applied, not written to the file. The policy follows the project's choice, not the
repository's visibility: a public repository is flagged to the human under every policy, but the policy is not
changed for it.

### Cost context

Sets the weight of billed minutes. Pull request feedback time always comes first; minutes come second, and weigh
less when they are free (public repositories on hosted runners) or flat-rate (self-hosted runners, where queue time
and runner saturation matter instead). When the key is missing and the repository is private on hosted runners,
assume minutes are billed and mark it as an assumption.

### Required checks

A redesign that renames or removes a required check blocks every pull request. Keep the names, or list the change
to the branch rules in the proposal as a step for an administrator.

## Example

A weather telemetry platform, private, on hosted runners:

```markdown
# cicd-pipelines

- Security policy: enforce
- Cost context: private repository, hosted runners, monthly minutes budget shared with two other repositories
- Required checks: ci-passed
- Platforms: GitHub Actions

## Notes

The platform's own actions are pinned by tag; third-party actions by commit SHA.
```
