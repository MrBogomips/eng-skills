---
summary: Sets up a React and TypeScript frontend, step by step, so that a new hand-written color, an unapproved component or a screen with no state matrix fails a check and existing screens stay as they are.
---

# ui-setup

Installs the checks that keep an interface consistent, one step at a time, on a new project or on one that has already
drifted. It can also describe an existing frontend without judging it.

## Why

Rules written for people and coding agents do not stop an interface from drifting: the next change ignores one, and
nothing fails. This skill puts each choice in a file a script reads. What is already in the code is counted and frozen,
so nobody has to fix it first, and only a new violation fails.

## Use cases

### Stop the drift without a cleanup

- **Context:** every change brings a new shade of the same color, or another button.
- **Action:** ask to set the project up, first step only.
- **Result:** design tokens behind the variables the screens already use, a baseline of the existing violations, and a
  check that fails on a new one, locally and in CI.

### Test every state of a screen without the backend

- **Context:** loading, empty and error states are seen only in production.
- **Action:** ask for the next step.
- **Result:** Storybook with accessibility violations as errors, types generated from the API contract, simulated data,
  and a check that asks each new screen for its state matrix.

### Know what is there

- **Context:** a frontend is inherited.
- **Action:** ask to describe it.
- **Result:** components, native controls, variables and hand-written values, with counts and `path:line` (the first
  eight places of a repeated value), and no judgement.

## How

### The three steps

| Step | What fails from then on |
|---|---|
| 1. Tokens and lint | a raw value or a primitive token in a style, a kit style overridden from a page, a native control where the kit has one, a view that imports the data layer, a new kit component nobody approved |
| 2. Storybook and states | a new kit component with no contract, a contract entry with no story, a new or changed screen with no state matrix, an accessibility violation in a story, API types behind their contract, an API error code with no state |
| 3. Visual references | a kit component or key page that looks different, a broken critical flow |

Each step works without the next, and is a pull request of its own.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Every change makes this frontend less consistent: set it up so that this stops.
Go on with the next step of the interface setup.
Describe this frontend: components, values written by hand, use of the theme variables.
The plugin has a new version: update the check scripts.
```

## Configuration

`.ui-skills/ui-setup.md`, in its front matter. The file is committed with the project. The setup fills it:

| Setting | In the template | What it changes |
|---|---|---|
| `stack` | React, TypeScript, Vite, Vitest | nothing in the scripts: it tells people and agents what the project uses |
| `api_contract`, `api_types`, `api_types_command` | none | the OpenAPI file, the types made from it, and the command that makes them, which must write to `{out}`: without it the check `api-types` reports "not run" |
| `api_error_schema` | none | the schema that lists the error codes; without it they are not compared with the states |
| `api_errors_without_state` | none | error codes no screen can meet |
| `api_simulation` | `fake-client` | `msw` for screens that call the API themselves |
| `decisions_dir` | none | the project's decision records, which the agent [`ui-reviewer`](../../agents/ui-reviewer.md) reads |
| `open_choices` | none | choices nobody has confirmed yet |

## Inputs and outputs

- **Settings files**: `.ui-skills/ui-setup.md`, with the stack, the API contract and the choices still open. Step 1 also
  creates, from their templates, `.ui-skills/ui-check.md`, `.ui-skills/ui-tokens.md`, `.ui-skills/ui-kit.md`,
  `.ui-skills/ui-feature.md` and `.ui-skills/ui-prototype.md`. A description creates none.
- **Scripts**: a copy in `.ui-skills/scripts/`, run with `node .ui-skills/scripts/ui-check.mjs level fast`.
- **Design tokens**: the source in `tokens/` and the compiled files in `src/tokens/`.
- **Baseline**: `ui/violations/baseline.json`, the violations that were there, by file and rule.
- **Project files**: dependencies and scripts in `package.json`, the tools' configuration, and a paragraph in `AGENTS.md`.
  Step 2 sets up Storybook in `.storybook/` and downloads its official skills into the project. Step 3 adds
  end-to-end tests in `tests/e2e/` and the comparison of images in `tests/visual/`. Each step is committed on a branch of its own.
- **CI**: a GitHub Actions workflow. In step 3 one job may write to the repository: it pushes candidate images to a
  branch and opens a pull request, or prints its link when GitHub Actions may not create one. The first
  time, there are no references: the slow level ends "not run", which CI shows as failed, until a person reviews and
  merges the proposed images.
- **Decisions**: offered to the project's register; without one they stay open in the settings file.
- **Survey**: a report on the terminal; nothing is written.

## Requirements

- A model of Sonnet class or above.
- Node.js 22.12 or later; React with TypeScript. The versions the plugin proves together are in
  [assets/versions.json](assets/versions.json); Storybook is proved from 11.0.2 to 11.1.0.

## Limitations

- React with TypeScript only. On another framework it surveys and stops. Steps 2 and 3 need Vite.
- The checks read values in `.css` files only. In code, every `style={{…}}` outside stories and tests is a violation,
  whatever its value; a style object passed by name is not seen. Values in Sass, Less, utility classes or CSS in
  JavaScript are not checked.
- The commands and the workflow are written for pnpm, and the workflow for GitHub Actions; with others, adapt them.
- Step 2 needs Storybook 11: with an older version the setup asks before upgrading, with a newer one it stops.
- API types need an OpenAPI contract in the repository: without one, nothing notices a changed API.
- Existing violations are frozen, not fixed, and counted by file and rule: replacing a frozen value with another one in
  the same file passes.
- Errors of the type checker and the linter are not frozen. Type checking that already fails stays out of the level until
  its errors are fixed. A linter the setup installs starts without the rules the existing code breaks; one the project
  already has is kept.
- Simulated responses with `msw` are not proven by the plugin's CI.

## Related skills

- **Pairs with**: [`ui-check`](../ui-check/README.md): runs the checks this skill installs and reads their reports.
- **Pairs with**: [`ui-tokens`](../ui-tokens/README.md): changes the design tokens after the setup.
- **Pairs with**: [`ui-kit`](../ui-kit/README.md): adds or changes a component of the kit after the setup.
- **Pairs with**: [`ui-feature`](../ui-feature/README.md): builds the screens, with their states, from step 2 on.
- **Pairs with**: [`ui-prototype`](../ui-prototype/README.md): needs no setup; the installed checks keep a prototype grey and apart.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): when it is installed, records the choices that are hard to undo.
