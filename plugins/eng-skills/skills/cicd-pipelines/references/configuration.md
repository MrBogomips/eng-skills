# Configuration

The project's tailoring file is `.eng-skills/cicd-pipelines.md` at its root, committed with the project, or the path
its `AGENTS.md` / `CLAUDE.md` gives. On first use the skill creates it from `assets/cicd-pipelines.md`, fills what the
repository shows, asks for the rest and tells the user. Only keys with a known value are written; the others are
left out, never written as a `{...}` placeholder. It holds only what the repository cannot tell: the path map,
job list and triggers live in the workflows, never here.

## Keys

The keys are in the file's YAML front matter; the body after it is prose for people and no script reads it. Keys
the skill does not know are kept as they are.

| Key | Values | Read from the repository first | Used for |
|---|---|---|---|
| `security_policy` | `enforce`, `report`, `ignore` | nothing: it is the project's choice | what the audit does with each finding ([security-audit.md](security-audit.md)) |
| `cost_context` | free text | the visibility and the runner labels in the workflows (hosted or self-hosted) | how much billed minutes weigh against feedback time |
| `required_checks` | list of check names | `gh api repos/OWNER/NAME/rules/branches/<branch>` and, with admin rights, `gh api repos/OWNER/NAME/branches/<branch>/protection` | the check names the redesigned pipeline must keep producing |
| `platforms` | list: `github-actions`, `azure-pipelines`, `gitlab-ci`, … | the CI folders present (`.github/workflows/`, `azure-pipelines.yml`, `.gitlab-ci.yml`, …) | which mechanisms apply |
| `visibility` | `public`, `private`, `internal` | `gh repo view --json visibility` | the public-repository flag; record it only when `gh` cannot read it |
| `branches` | list of `{name, role, verification}`: `role` is `development`, `acceptance`, `pre-production` or `production`; `verification` is `light` or `full` | the branches pull requests and deployments target, and the branch rules | how deep the verification is on each branch (EFF-2, [branch roles](#branches)) |

### The earlier form

Before version 0.12.0 the file held one bullet per key in its body. When the skill writes the pipeline, it rewrites
such a file with the keys in the front matter, keeps every value and the notes, and tells the user; a review reads
it as it is and offers the migration:

| Bullet | Key | Conversion |
|---|---|---|
| `- Security policy: report` | `security_policy` | as it is |
| `- Cost context: …` | `cost_context` | as it is, quoted |
| `- Required checks: a, b` | `required_checks` | `[a, b]` |
| `- Platforms: GitHub Actions` | `platforms` | `[github-actions]`, lowercase with dashes |
| `- Visibility: public` | `visibility` | as it is |
| any other bullet | its words in lowercase, joined by `_` | as it is, quoted |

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

### Branches

The verification is proportionate to the branch a change lands on (EFF-2); the full verification never disappears, it
moves to where the risk calls for it.

- `pre-production` and `production`: always `full`, and blocking before a promotion to them. A file that says
  otherwise is not followed; say so to the user.
- `development`: `light` allows quick same-day integrations: the pull request runs the jobs its change scope selects,
  and the slow suites (end-to-end, long integration) wait for the scheduled run. `full` runs everything on every
  merge.
- `acceptance`: the team decides; advise `full` when acceptance is where clients or testers see the product.

With no `branches` key, the integration branch is `development` with `full` verification: the behaviour before this
key existed. `light` needs a scheduled run in the workflows (SKILL.md, section 6): without one, the slow suites
would never run.

## Example

A weather telemetry platform, private, on hosted runners:

```markdown
---
security_policy: enforce
cost_context: 'private repository, hosted runners, monthly minutes budget shared with two other repositories'
required_checks: [ci-passed]
platforms: [github-actions]
branches:
  - {name: develop, role: development, verification: light}
  - {name: main, role: production, verification: full}
---

# cicd-pipelines

## Notes

The platform's own actions are pinned by tag; third-party actions by commit SHA.
```
