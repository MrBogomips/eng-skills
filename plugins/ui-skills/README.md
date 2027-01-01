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

**Result:** A matrix of its states for a person to approve, then the page with a tested story for each.

### Choose between two flows

**Context:** Nobody agrees on the order of the steps.

**Action:** Ask for something people can click through.

**Result:** One grey page to open with a double click, and a record of who decides.

## How

### From an open question to a checked screen

A new screen starts at step 3. The first two steps come before it only when there is something to settle. A change to the kit
alone starts at 3a.

```mermaid
flowchart LR
  accTitle: From an open question to a checked screen
  accDescr: A prototype settles the steps of a flow and a mockup settles the look, when either is open. The screen is built once its approver has approved its state matrix, with new components approved on their own. The checks run before the change is done and in CI.
  p[1. prototype] --> m[2. mockup]
  m -->|your yes| s[3. screen]
  k[3a. component] -->|approved| s
  s --> c[4. check]
%% ink1: s
%% ink2: k
%% ink3: p m
```

| Step | When | Who approves |
|---|---|---|
| 1. Prototype, with [`ui-prototype`](skills/ui-prototype/README.md) | the steps of a new flow are undecided | the person or role that the prototype's record names decides which version won |
| 2. Mockup, with [`ui-mockup`](skills/ui-mockup/README.md) | the look of the screen is to be agreed before any code | you, with a yes in the conversation |
| 3. Screen, with [`ui-feature`](skills/ui-feature/README.md) | a screen is built or changed | the approver of the screens, on the state matrix (one row for each state users can see), before the code |
| 3a. Component, with [`ui-kit`](skills/ui-kit/README.md) | the kit needs a new component or a change to one | the approver of the kit, on the proposal, before the code |
| 4. Check, with [`ui-check`](skills/ui-check/README.md) | before a change is done, then in CI | nobody for the checks; a person reviews and merges new reference images |

`ui-feature` writes the prototype's outcome in the state matrix, whose rows start from the approved mockup too. Once the
matrix is approved, it deletes the prototype's folder in the change that builds the first screen. A prototype and a
mockup need no setup; the matrix of states comes with step 2 of the [setup](skills/ui-setup/README.md), and the
reference images with its step 3.

### What counts as an approval

| What | How it is approved | What reopens it |
|---|---|---|
| Mockup | You say yes in the conversation, and the skill writes who and when in `mockup/states.md`. Silence, or a request to build, is not a yes | any change to the mockup |
| New component, or a change to its contract | The approver fills `approved_by` and `approved_on` in `ui/proposals/<component>.md` | a change to the contract |
| States of a screen | The approver fills the same two fields in `ui/features/<screen>/states.md` | a change to a state |

For a component and for the states, a yes in the chat is not enough, and the skills never fill the two fields. The approval of a
mockup does not approve the states.

The approvers are the settings `kit_approver` and `feature_approver`. Their initial values, `interface-owner` and
`frontend-owner`, are only role names: who answers for the kit, and who answers for the screens. The setup
asks who approves when the repository does not show it, and you can write a name there. No script reads the two settings:
the checks see that the fields are filled, not who filled them.

### What a change cannot do

A change to a screen cannot turn its own checks green. One that also edits the checks, their configuration, the frozen
violations or the reference images fails, and reference images are made only in CI, in a pull request of their own. The
cost is one more pull request when a check has to change.

### The check scripts

A check script exits with 0 when it passed, 1 when it failed, 3 when it did not run and 2 for a wrong command. In the scripts of
`sec-skills` and `ops-skills`, "did not run" is 2.

The scripts are a copy in your project: they do not follow an update of the plugin until you ask for it, and new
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

- [`ui-reviewer`](agents/ui-reviewer.md): reviews a pull request, read-only, for what the checks cannot see, such as
  components that nearly duplicate each other. `ui-check` offers it.

It runs on the model your session uses, or on the one you set for subagents with `CLAUDE_CODE_SUBAGENT_MODEL`. It is yellow
in Claude Code, the color of the agents that read files and run commands.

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

Each skill but `ui-mockup` keeps the project's choices in `.ui-skills/<skill>.md`, in the YAML front matter. The file is
committed with the project. Edit it by hand. The setup creates it, and a skill that finds its own missing creates it,
except `ui-check`. The skill's README lists its settings, with the values the template starts from. Never set one key in
two files: the `tailoring` check then fails, and the others report "not run".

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
- the settings files and the copied check scripts in `.ui-skills/`.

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
