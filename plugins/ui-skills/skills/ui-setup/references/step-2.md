# Step 2: Storybook, state matrices and API types

After it, every new screen has a matrix of its states and a story for each, tested without the backend with
accessibility violations as errors, and a changed API contract fails the check.

1. **Storybook.** Install the packages of step 2, then [../assets/storybook/main.ts](../assets/storybook/main.ts) and
   [preview.tsx](../assets/storybook/preview.tsx) in `.storybook/`, with the project's own global styles. Keep
   `a11y: { test: 'error' }`: the check `toolchain` fails without it. Add the `storybook` test project of
   [../assets/vite.config.ts](../assets/vite.config.ts) to the project's configuration.
2. **Official Storybook skills**, for the installed version, from the project's root:
   `pnpm dlx skills@latest add 'storybookjs/skills#v<version>' --yes --agent claude-code universal --copy`. They write
   stories and look components up; ui-kit and ui-feature call them. Never edit them.
3. **API types.** With an OpenAPI contract in the repository, generate the types with `openapi-typescript` and set
   `api_contract`, `api_types` and `api_types_command`. The generator needs the JavaScript API of TypeScript 5: when
   the project is on a later version, put it in a small package with its own TypeScript, as
   [../assets/api-types/package.json](../assets/api-types/package.json), in a pnpm workspace that lists `tools/*`.
   Replace the hand-written types of the data layer with the generated ones. With no contract, leave the keys null,
   take the part `api-types` out of the level, and say that nothing notices a changed API.
4. **Data layer.** In `data_dir`: an interface for the calls, its real client, and a fake one that settles as a story
   tells it (answer, declared error code, never). Screens that still call the API themselves keep doing so until they
   are changed: `api_simulation: msw` gives their stories simulated responses meanwhile.
5. **Raise the step** to 2 and rewrite the baseline: it now freezes the existing components with no contract and the
   screens with no matrix. The first change to a frozen screen writes its matrix.
6. **CI.** Add to the job `fast` the lines marked step 2, which install the test browser.

Close this as a change of its own. A screen the user asked to cover comes next, with ui-feature, on a branch from this
one: a change that touches a screen and the checks together fails by design (UI-D2).

**See each one fail:** a story whose element has no accessible name; a type edited by hand in `api_types`; a new
screen with no matrix.
