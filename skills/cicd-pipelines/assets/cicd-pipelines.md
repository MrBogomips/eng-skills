# cicd-pipelines

How this project's CI/CD is tailored. Read by the `cicd-pipelines` skill. Record only what the repository cannot
tell; edit the values, and leave out a key whose value is unknown. Meaning of each key: the skill's
`references/configuration.md`.

- Security policy: {enforce | report | ignore}
- Cost context: {who pays for the minutes and what matters more, for example "private repository, hosted runners,
  monthly minutes budget" or "self-hosted runners, queue time is the constraint"}
- Required checks: {the check names branch rules require on the integration branch, comma separated}
- Platforms: {CI/CD platforms in use, for example "GitHub Actions"}

## Notes

{Project rules on CI/CD the keys do not hold, for example whether the platform's own actions are pinned to a commit
SHA. Add `- Visibility: public | private | internal` above only when `gh` cannot read it.}
