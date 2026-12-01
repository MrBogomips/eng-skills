# Definition of Done

## Requirements

- [ ] Unit tests pass: `python3 -m unittest discover tests`
- [ ] Plugin manifest and components are valid: `claude plugin validate . --strict`
- [ ] Pull request merged into `main`
- [ ] For a new or changed skill or agent:
  - [ ] its gate outcome and runs with the skill are recorded in `drafts/<skill>-baseline.md`
  - [ ] its README states what it does, its requirements and its limits
- [ ] When a README the site translates changed:
  - [ ] Italian translations are fresh: `cd site && node scripts/i18n.mjs status --check`
  - [ ] Site sources are consistent: `cd site && node check.mjs`
- [ ] `plugin.json` version is raised for a user-visible change

## On Done

- Never touch: `.codex/`, `drafts/cicd-pipeline-decisions.md`, worktree `feature/cicd-pipelines`
