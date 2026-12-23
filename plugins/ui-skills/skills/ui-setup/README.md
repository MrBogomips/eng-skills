---
summary: Sets up a React and TypeScript frontend, one step at a time, so that a new hand-written color, an unapproved component or a screen with no list of states fails a check, and existing screens stay as they are.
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
  and a check that asks each new screen for the list of its states.

### Know what is there

- **Context:** a frontend is inherited.
- **Action:** ask to describe it.
- **Result:** components, native controls, variables and hand-written values, with counts and `path:line`, and no
  judgement.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Every change makes this frontend less consistent: set it up so that this stops.
Go on with the next step of the interface setup.
Describe this frontend: components, values written by hand, use of the theme variables.
The plugin has a new version: update the check scripts.
```

## Inputs and outputs

- **Tailoring file**: `.ui-skills/ui-setup.md`, with the stack, the API contract and the choices still open. The setup
  also creates the files of the other skills of the plugin, from their templates.
- **Scripts**: a copy in `.ui-skills/scripts/`, run with `node .ui-skills/scripts/ui-check.mjs level fast`.
- **Baseline**: `ui/violations/baseline.json`, the violations that were there, by file and rule.
- **Project files**: dependencies and scripts in `package.json`, the tools' configuration, and a paragraph in `AGENTS.md`.
  Step 2 also downloads the official Storybook skills into the project.
- **CI**: a GitHub Actions workflow. Another CI can call the same scripts. In step 3 one job may write to the
  repository: it pushes the candidate images to a branch and opens a pull request, or prints its link when the
  repository does not let GitHub Actions create one. The first run has no references: it ends "not run".
- **Decisions**: offered to the project's register; without one they stay open in the tailoring file.
- **Survey**: a report on the terminal. It writes nothing in the project.

## Requirements

- A model of Sonnet class or above.
- Node.js 22.12 or later; React with TypeScript. The versions the plugin proves together are in
  [assets/versions.json](assets/versions.json).

## Limitations

- React with TypeScript only. On another framework it surveys and stops. Steps 2 and 3 need Vite.
- The checks read values in `.css` files only. In code, every `style={{…}}` is a violation, whatever its value; a style
  object passed by name is not seen. Values in Sass, Less, utility classes or CSS in JavaScript are not checked. The
  survey also counts hex colors and color functions in code, and says how many Sass, Less and Stylus files it left out.
- The commands and the workflow are written for pnpm, and the workflow for GitHub Actions; with others, adapt them.
- Step 2 needs Storybook 11: with an older version the setup asks before upgrading, with a newer one it stops.
- API types need an OpenAPI contract in the repository: without one, nothing notices a changed API.
- Existing violations are frozen, not fixed, and counted by file and rule: replacing a frozen value with another one in
  the same file passes. Errors of the type checker and of the linter are not frozen: type checking stays out of the level
  until they are fixed, and the linter the setup installs starts without the rules the existing code breaks.
- Simulated responses with `msw` are not proven by the plugin's CI.

## The three steps

| Step | What fails from then on |
|---|---|
| 1. Tokens and lint | a raw value or a primitive token in a style, a kit style overridden from a page, a native control where the kit has one, a view that imports the data layer, a new kit component nobody approved |
| 2. Storybook and states | a new kit component with no contract, a contract entry with no story, a new or changed screen with no list of states, an accessibility violation in a story, API types behind their contract |
| 3. Visual references | a kit component or key page that looks different, a broken critical flow |

Each step works without the next, and is a pull request of its own.

## Related skills

- **Workflow**: [ui-check](../ui-check/SKILL.md) runs the checks this skill installs and reads their reports.
- **Workflow**: [ui-tokens](../ui-tokens/SKILL.md) changes the design tokens after the setup.
- **Workflow**: [ui-kit](../ui-kit/SKILL.md) adds or changes a component of the kit after the setup.
- **Workflow**: [ui-feature](../ui-feature/SKILL.md) builds the screens, with their states, from step 2 on.
