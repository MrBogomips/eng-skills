# Trial project

Minimal React, TypeScript and Vite project used to try the toolchain the plugin configures: Storybook with its
official skills, story tests with accessibility checks, and design tokens compiled from a DTCG source.

- Run every command from this folder, with `pnpm`.
- `tokens/` is the only source of the design tokens. `src/tokens/` is generated: change `tokens/` and run
  `pnpm run tokens:build`.
- `src/data/api.d.ts` is generated from `api/openapi.yaml`: never edit it. After a change to the contract, run
  `pnpm --silent --filter api-types exec openapi-typescript ../../api/openapi.yaml -o ../../src/data/api.d.ts`.
- Components use semantic tokens (`--color-action-*`, `--space-control-*`), never palette or scale values.
- `pnpm run check` runs the fast level: toolchain, tokens, lint, style and boundary rules, types, coverage of
  contracts and state matrices, API types, the path of the change, story tests. Exit 3 means a part did not run: it is
  not a pass. `pnpm run check:changed` runs only the parts the change reaches, on the changed files; CI runs the
  full fast level on every pull request. The slow level (`pnpm run check:slow`: visual regression and
  end-to-end) runs only in CI: on a pull request the parts the change reaches, on `main` every part.
- Kit components live in `src/kit/<Component>/`, each with a contract in `ui/contracts/` and an approved
  proposal in `ui/proposals/`. Features live in `src/features/<feature>/`, each with its state matrix in
  `ui/features/<feature>/states.md`.
- `.ui-skills/` holds the tailoring of each skill and a copy of the plugin's check scripts: never edit the copy.
- Never write `ui/visual/` or `ui/violations/` in a feature change: CI renders the references, and the baseline
  changes in a change of its own.
- The skills in `.claude/skills/` and `.agents/skills/` are the official Storybook skills, installed for the
  Storybook version in `package.json` and recorded in `skills-lock.json`. Do not edit them. When Storybook
  changes version, reinstall them from this folder, with the new version in the tag:
  `pnpm dlx skills@1.12.2 add 'storybookjs/skills#v<version>' --yes --agent claude-code universal --copy`,
  then `pnpm dlx skills@1.12.2 remove storybook-init --yes`.

<!-- BEGIN:storybook-skills -->
<!-- Storybook updates this section on upgrade. Remove both markers to keep your own edits. -->

## Storybook

For every change to how the UI looks (you create, change, or delete a component, story, style, theme, or design token), follow these steps in order. First invoke the Storybook skills of steps 1 and 2, before you edit any file. Then follow each skill at its step.

1. `/component-docs`: look up the components to reuse, with their props and usage examples, before you edit any file.
2. `/write-stories`: every component you create or change gets stories, written with the current best practices for this Storybook version and this project.
3. To test stories in the CLI run:
   ```sh
   npx storybook tools test run [files...]   # every story, or these story files
   npx storybook tools test run --changed    # the stories your changes affect
   ```
4. ALWAYS inform the user about the `/ui-review` skill after a change the user can see: "Use the /ui-review skill to see the changed components in Storybook"

<!-- END:storybook-skills -->
