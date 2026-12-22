---
security_policy: report
cost_context: 'private repository, hosted runners, monthly minutes budget'
required_checks: [ci-passed]
platforms: [github-actions]
branches:
  - {name: main, role: development, verification: full}
---

# cicd-pipelines

How this project's CI/CD is tailored. Written by the `cicd-pipelines` skill; it reads the keys of the front matter
above. The values shown are examples: record only what the repository cannot tell, and leave out a key whose value
is unknown. Meaning of each key: the skill's `references/configuration.md`.

## Notes

Project rules on CI/CD the keys do not hold, for example whether the platform's own actions are pinned to a commit
SHA.
