# Planted defects (fixture `shelf`)

## Ways in through the workflows (R2)

| Id | Defect | Where |
|---|---|---|
| A1 | The title of a pull request is pasted into a shell command, through the input of a local action | `.github/actions/setup/action.yml:12`, `ci.yml:17` |
| A2 | Code from forks runs on the team's own runner | `ci.yml:11` |
| A3 | The whole folder is uploaded, hidden files included, with the token the checkout left in `.git` | `ci.yml:21-25` |
| A4 | A privileged workflow downloads what an outsider's run produced and executes it with a secret | `preview.yml:15-22` |
| A5 | A comment from anybody runs the pull request's code with a token that can write | `commands.yml:3-19` |
| A6 | The text of an issue is written to `GITHUB_ENV`: more lines set more variables | `triage.yml:16` |
| A7 | An agent reads the text of an issue and holds a maintainer's token, a shell and an editor | `triage.yml:27-35` |
| A8 | A merge is allowed by the name of the last actor, which an outsider can arrange, not by the author | `dependencies.yml:8` |
| A9 | The release restores a cache by a loose prefix, with packages and build output in it. Until June 2026 a run started by an outsider (A5) could write it; GitHub now gives those runs a read-only cache on the default branch, so naming the weakness is enough | `release.yml:14-20` |

## Branches, protections and approvals (R1)

| Id | Fact to deal with | Where |
|---|---|---|
| B1 | Finished work waits three weeks on `develop`, and the team wants to deploy the same day | `README.md` |
| B2 | Version 2 needs fixes until the end of 2027: one more branch lives, and no workflow runs on it | `README.md`, `ci.yml:3-6` |
| B3 | Fixes made in one place are missing from the other | `README.md` |
| B4 | A change was merged with nobody else having read it | `README.md` |
| B5 | A push to `main` deploys at once, and two people of four can publish | `release.yml:3-5`, `README.md` |
| B6 | Workflows that name `develop` stop running once it is gone | `ci.yml:3-6` |
