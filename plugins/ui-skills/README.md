# ui-skills

Claude Code plugin with skills for the frontend flow: design tokens, UI kit, features, prototypes and checks.
The guide stack is React, TypeScript, Storybook and Playwright.

## Skills

| Skill | What it does |
|-------|--------------|
| [`ui-setup`](skills/ui-setup/README.md) | Sets a project up in three steps, taken one at a time, and freezes the violations it already has; describes an existing frontend without judging it |
| `ui-tokens` | Changes the DTCG design tokens and keeps the compiled outputs and the token checks in step |
| `ui-kit` | Adds or changes a kit component: proposal, contract before markup, stories for every variant, state and keyboard requirement |
| [`ui-prototype`](skills/ui-prototype/README.md) | Makes a clickable grey prototype that settles one open question about a new flow, records who decides and when it ends, and hands the outcome to the real screens |
| `ui-feature` | Builds a screen from the kit: decides the path (composition, component, new flow), writes and gets approval for the state matrix, one page story per state |
| `ui-check` | Runs the two check levels and reads their reports |

The `ui-reviewer` agent reviews a pull request read-only for what the checks cannot see: near-duplicate
components, views that know about data, incomplete state matrices, assertions that verify nothing, check levels or CI
workflows that no longer run what they should.

Each skill keeps the project's choices in `.ui-skills/<skill>.md`, in the file's YAML front matter; `ui-setup`
creates these files. Rule catalogs, pattern cards and the list of checks are under `skills/<skill>/references/`.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install ui-skills@mrbogomips
```

Then, in your project, ask for the first step: "Set this frontend up so that it stays consistent, first step only."
See [`ui-setup`](skills/ui-setup/README.md).

To try out a flow before building it, no setup is needed: see [`ui-prototype`](skills/ui-prototype/README.md).

## Checks

The check scripts are in `skills/ui-check/scripts/`: Node.js, copied into the project's `.ui-skills/scripts/`.
They exit with 0 when the check passed, 1 when it failed and 3 when it did not run: a check that did not run is
never reported as passed. When the environment variable `HARNESS_TRACE_DIR` names an absolute folder, each run of a
script or of a skill appends one event, with names, times and outcomes only, to `ui-skills.jsonl` in that folder.

- **Fast level**, at every close, within two minutes: Storybook version and skills, tokens, the linter, style and
  boundary rules against a frozen baseline, types, coverage of contracts and state matrices by stories with
  assertions, API types equal to what the contract generates, the path of the change, story tests with accessibility
  as an error.
- **Slow level**, in CI on every pull request: visual regression of kit stories and key pages, end-to-end flows
  with a page accessibility scan.

A level runs only the parts of the steps already set up, and lists the others as not installed.

Each run is sized to the change it checks, and the full run moves rather than disappears. On a pull request the
slow level runs only the parts the change reaches; on the integration branch, and before a promotion, every level
runs in full. `level fast --changed` runs the fast level on the changed files, while CI runs it in full on every
pull request. A path no part declares makes the whole level run. CI caches are written only from the integration
branch.

Defenses keep a change from turning its own checks green:

- a feature declared as a composition fails when its diff touches the kit;
- a feature change may not touch the checks, their configuration, thresholds, baselines or visual references;
- visual references are rendered only in CI, in a pinned browser image, and change in a pull request of their
  own: when references are missing or differ, CI pushes candidate images to `visual-references/<branch>`. The workflow
  `ui-setup` installs then opens the pull request for a person to review, or prints its link when the repository does
  not let GitHub Actions create pull requests;
- frozen violations, inline rule disables and skipped tests can only decrease.

## Trial project

`trial/` is a small React, TypeScript and Vite application set up as the skills set up a project:

- a kit of components in `src/kit/`, with contracts in `ui/contracts/` and approved proposals in
  `ui/proposals/`;
- Storybook 11 with its official skills, installed with the Storybook tooling and recorded in
  `skills-lock.json`;
- design tokens in the DTCG 2025.10 format in `tokens/`, compiled by Terrazzo to CSS variables and typed
  JavaScript in `src/tokens/`, with a light and a dark theme;
- the tailoring files and the copied check scripts in `.ui-skills/`.

Requirements: Node.js 22.12 or later and pnpm. From the plugin's folder:

```sh
pnpm --dir trial install --frozen-lockfile
pnpm --dir trial exec playwright install chromium
pnpm --dir trial run check        # fast level
pnpm --dir trial run storybook    # browse the stories
```

## Suite conformance

The plugin follows contract 0.5 of the suite and works on its own. `filierai.yml` declares the contract,
principles and taxonomy versions and the skills the plugin ships; `PRINCIPLES.md` is a generated copy of the
suite principles. CI runs the suite conformance checks on every pull request.

## License

MIT. See [LICENSE](LICENSE).
