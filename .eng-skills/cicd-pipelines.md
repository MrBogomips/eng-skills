---
required_checks: [ci-ok]
platforms: [github-actions]
branches:
  - {name: main, role: development, verification: full}
---

# cicd-pipelines

How this project's CI/CD is tailored. Written by the `cicd-pipelines` skill; it reads the keys of the front matter
above. Meaning of each key: the skill's `references/configuration.md`.

## Notes

- `ci-ok` is the one check to require; the branch rules of the repository do not require any yet.
- Every action is pinned to a commit SHA, with its version in a comment.
- The checks of a plugin run when its folder changes, and all of them when a shared file changes. The Pages workflow
  checks the site.
