---
summary: Claude Code skills and checks that keep a React and TypeScript frontend consistent while coding agents and people change it, from design tokens to visual regression.
---

# ui-skills

A Claude Code plugin that keeps a React and TypeScript frontend consistent while coding agents and people change it:
design tokens, a kit of components, screens with their states, mockups and throwaway prototypes, and the checks that hold them
together, which run in CI without the plugin.

## Why

A coding agent builds a good screen when asked. The tenth screen has its own button, its own green, and no error state,
because nothing failed when guidance was ignored. These skills write each choice in a file a script reads, freeze what
is already there, and make the next violation fail. A person still approves the components and the states of a screen.

## Use cases

### Stop an interface from drifting

**Context:** You have a working frontend where every page brings another shade of the same color.

**Action:** Ask to set it up, first step only.

**Result:** The violations you have are frozen in a file, and a new one fails the check.

### Build a screen with every state

**Context:** The setup is at its second step. You need a page that loads data, and empty and error states are usually seen in production.

**Action:** Ask for the page.

**Result:** A list of its states for a person to approve, then the page with a tested story for each.

### Choose between two flows

**Context:** Nobody agrees on the order of the steps.

**Action:** Ask for something people can click through.

**Result:** One grey page to open with a double click, and a record of who decides.

## How

A change to a screen cannot turn its own checks green. One that also edits the checks, their configuration, the frozen
violations or the reference images fails, and reference images are made only in CI, in a pull request of their own. The
cost is one more pull request when a check has to change.

The check scripts are a copy in your project: they do not follow an update of the plugin until you ask for it, and new
scripts may find more.

## Included components

| Skill | What it does |
|---|---|
| [`ui-setup`](skills/ui-setup/README.md) | Sets a project up in three steps, or describes the frontend you have |
| [`ui-tokens`](skills/ui-tokens/README.md) | Changes design tokens and keeps the compiled styles in step |
| [`ui-kit`](skills/ui-kit/README.md) | Adds or changes a component of the kit |
| [`ui-prototype`](skills/ui-prototype/README.md) | Settles an open question about a flow with a throwaway page |
| [`ui-mockup`](skills/ui-mockup/README.md) | Draws a screen as it will look, with its states, to be approved before it is built |
| [`ui-feature`](skills/ui-feature/README.md) | Builds a screen from the kit, with all its states |
| [`ui-check`](skills/ui-check/README.md) | Runs the checks and reads their reports |

## Agents

- `ui-reviewer`: reviews a pull request, read-only, for what the checks cannot see, such as components that nearly
  duplicate each other.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install ui-skills@mrbogomips
```

**Standalone skills: no, plugin only.** The skills share scripts and send you from one to another.

## Quick start

```text
Describe this frontend: components, values written by hand, use of the theme variables.
```

You get counts, with the first files and lines of each, and nothing in the project changes. To start the setup, ask: "Set this
frontend up so that it stays consistent, first step only."

## Requirements

- Node.js 22.12 or later. The setup needs a frontend in React and TypeScript; a prototype or a mockup needs no setup,
  and a mockup works with any technology.
- Steps 2 and 3 of the setup use Vite and Storybook 11, proved from 11.0.2 to 11.1.0.

## Configuration

Each skill but `ui-mockup` keeps the project's choices in `.ui-skills/<skill>.md`, in the YAML front matter: commit these files and edit
them by hand. The setup creates them. The skill's README lists its settings. Never set one
key in two files: every check then reports "not run".

The environment variable `HARNESS_TRACE_DIR`, unset by default, names an absolute folder. Each run of a skill or of a
script then appends one event to `ui-skills.jsonl` there: names, times and outcomes only.

## Limitations

- Other frameworks get the description of what is there, and no setup.
- The checks read values in `.css` files. Sass, Less, utility classes and CSS in JavaScript are not checked.
- The commands and the workflow are written for pnpm and GitHub Actions: with others, adapt them.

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
