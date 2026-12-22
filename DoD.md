# Definition of Done

## Requirements

- [ ] For each plugin the change touches, or for all of them after a change to shared files, from `plugins/<plugin>/`:
  - [ ] Unit tests pass: `python3 -m unittest discover tests`, or the command in the plugin's `AGENTS.md`
  - [ ] Plugin manifest and components are valid: `claude plugin validate . --strict`
- [ ] When `.github/scripts/` changed: `python3 -m unittest discover .github/scripts`
- [ ] `ci-ok` is green on the pull request
- [ ] Pull request merged into `main`
- [ ] For a new or changed skill or agent:
  - [ ] its gate outcome and runs with the skill are recorded in `drafts/<skill>-baseline.md`
  - [ ] its README states what it does, its requirements and its limits
- [ ] When a README the site translates changed:
  - [ ] No Italian translation is stale: `cd site && node scripts/i18n.mjs status` (a page nobody translated yet is
    `missing`, and the site shows it in English)
  - [ ] Site sources are consistent: `cd site && node check.mjs`
- [ ] The plugin's `plugin.json` version is raised for a user-visible change, with its `CHANGELOG.md` entry

## On Done

- Never touch: `.codex/`, `drafts/cicd-pipeline-decisions.md`, worktree `feature/cicd-pipelines`
