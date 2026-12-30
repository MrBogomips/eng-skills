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
| `scripts/record-run.mjs` | Writes the execution trace of a skill's own run: each skill calls it first and when it stops |
| `evals/` | Eval cases. `evals/shared/` prepares their project: it takes the installed files from the plugin itself |
| `trial/` | Minimal React project used to try the toolchain the plugin configures. Not part of the plugin |

A skill reads only its own tailoring file, except that:

- `ui-setup` creates the files of the other skills and raises `step` in `ui-check.md`;
- `ui-kit` and `ui-feature` read that `step`;
- `ui-feature` reads `api_simulation` in `ui-setup.md`;
- `ui-feature` and the scripts read `prototype_dir` in `ui-prototype.md`; an older project may still hold it in
  `ui-feature.md`, and `ui-prototype` and `ui-setup` move it.

The scripts read them all as one set of settings.

`ui-mockup` has no tailoring file: the project chooses nothing for it beyond where working documents live, which its
instruction file says. The contract asks C1 of every skill, so `filierai.yml` declares it as a known deviation.

## Toolchain the plugin configures

- The plugin configures the official Storybook skills in the target project. It does not copy or rewrite them.
- Design tokens have one source, in the DTCG format. Compiled outputs are generated and never edited by hand.
- Pin exact versions in `trial/`. CI runs the trial checks with the pinned Storybook version.
- `trial/.ui-skills/scripts/` is a copy of `skills/ui-check/scripts/` without its tests, as the plugin installs it
  in a project. Change the plugin's scripts, then copy them; CI fails when the copy differs.
- `trial/.ui-skills/ui-check.md` names files outside the trial by their path from the repository root, with a
  leading `/`.
- `skills/ui-setup/assets/` holds the files the setup installs. Most equal a file of `trial/`, and a test keeps them
  equal: change both.
- `trial/tools/api-types/` holds the generator of the API types with its own TypeScript 5, whose JavaScript API it
  needs. After a change to `trial/api/openapi.yaml`, regenerate the types as `trial/AGENTS.md` says.
- Visual references in `trial/ui/visual/` are rendered only by CI and reach `main` in a pull request of their own.

## Agents

`ui-reviewer` keeps `Bash` although it only reads: it needs `git diff` against the base and the output of the check
scripts, which its caller could otherwise shorten or judge.

## Commands

| Task | Command |
|------|---------|
| Install the trial project | `pnpm --dir trial install --frozen-lockfile` |
| Run the fast level | `pnpm --dir trial run check` |
| Test the check scripts | `cd trial && node --test '../skills/ui-check/scripts/test/*.test.mjs'` |
| Copy the scripts into the trial | `rsync -a --delete --exclude test skills/ui-check/scripts/ trial/.ui-skills/scripts/` |
