# ui-skills

Claude Code plugin with skills for the frontend flow: design tokens, UI kit, features, prototypes and checks.
The guide stack is React, TypeScript, Storybook and Playwright. The rules of the whole repository are in the
`AGENTS.md` at its root: this file adds what holds only here. Paths and commands are relative to this folder.

## Layout

| Path | Role |
|------|------|
| `.claude-plugin/plugin.json` | Plugin manifest |
| `filierai.yml` | Suite declaration: contract, principles and taxonomy versions, skills and their capabilities |
| `PRINCIPLES.md` | Generated copy of the suite principles. Never edited by hand |
| `skills/`, `agents/` | Plugin content. The check scripts and their tests are in `skills/ui-check/scripts/` |
| `scripts/` | Repository CI helpers. Not part of the plugin |
| `trial/` | Minimal React project used to try the toolchain the plugin configures. Not part of the plugin |

## Toolchain the plugin configures

- The plugin configures the official Storybook skills in the target project. It does not copy or rewrite them.
- Design tokens have one source, in the DTCG format. Compiled outputs are generated and never edited by hand.
- Pin exact versions in `trial/`. CI runs the trial checks with the pinned Storybook version.
- `trial/.ui-skills/scripts/` is a copy of `skills/ui-check/scripts/` without its tests, as the plugin installs it
  in a project. Change the plugin's scripts, then copy them; CI fails when the copy differs.
- `trial/.ui-skills/ui-check.md` names files outside the trial by their path from the repository root, with a
  leading `/`.
- Visual references in `trial/ui/visual/` are rendered only by CI and reach `main` in a pull request of their own.

## Commands

| Task | Command |
|------|---------|
| Install the trial project | `pnpm --dir trial install --frozen-lockfile` |
| Run the fast level | `pnpm --dir trial run check` |
| Test the check scripts | `cd trial && node --test '../skills/ui-check/scripts/test/*.test.mjs'` |
| Copy the scripts into the trial | `rsync -a --delete --exclude test skills/ui-check/scripts/ trial/.ui-skills/scripts/` |
