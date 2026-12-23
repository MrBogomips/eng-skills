# Step 2: Storybook, state matrices and API types

After it, every new screen has a matrix of its states and a story for each, tested without the backend with
accessibility violations as errors, and a changed API contract fails the check.

1. **Storybook.** Install the packages of step 2, then [../assets/storybook/main.ts](../assets/storybook/main.ts) and
   [preview.tsx](../assets/storybook/preview.tsx) in `.storybook/`, with the project's own global styles. Keep
   `a11y: { test: 'error' }`: the check `toolchain` fails without it. Add the scripts `storybook` (`storybook dev -p
   6006`) and `build-storybook` (`storybook build`) to `package.json`, and the `storybook` test project of
   [../assets/vite.config.ts](../assets/vite.config.ts) to the project's configuration. Once `test.projects` exists,
   Vitest runs only the projects it lists: when the project has tests of its own, give them an entry too, and see the
   same number of tests run before and after.
2. **Official Storybook skills**, for the installed version, from the project's root:
   `pnpm dlx skills@1.12.2 add 'storybookjs/skills#v<version>' --yes --agent claude-code universal --copy`, then
   `pnpm dlx skills@1.12.2 remove storybook-init --yes`: this step replaces it. They write stories and look components
   up; ui-kit and ui-feature call them. Never edit them.
3. **API types.** With an OpenAPI contract in the repository, generate the types with `openapi-typescript` and set
   `api_contract`, `api_types` and `api_types_command`. The generator needs the JavaScript API of TypeScript 5: when
   the project is on a later version, put it in a small package with its own TypeScript, as
   [../assets/api-types/package.json](../assets/api-types/package.json), in a pnpm workspace that lists `tools/*`.
   Replace the hand-written types of the data layer with the generated ones; those written in a screen are replaced
   when the screen is next changed. When the contract lists its error codes (an `enum`, or constants), set
   `api_error_schema` to the schema, or `schema.field`, that holds it; otherwise leave it null and say that error codes are
   not compared. With no contract, leave the keys null,
   take the part `api-types` out of the level, and say that nothing notices a changed API.
4. **Simulated data.** Screens that take their data through `data_dir` get an interface for the calls, its real client,
   and a fake one that settles as a story tells it (answer, declared error code, never). Screens that call the API
   themselves keep doing so until they are changed: when all of them do, write no client nobody uses. For their stories,
   set `api_simulation: msw`, add `msw` and its Storybook integration as exact dev dependencies and start it in
   `.storybook/preview.tsx` with a last handler for every path of the API that answers with a network error. A warning
   on unanswered calls is not enough: it reports the call and lets it through to the development proxy. Prove it with a
   temporary story that makes a call nothing answers: it gets a network error, not an answer from the proxy. Then remove
   the story. `versions.json` does not list the two packages: say that the
   plugin does not prove them.
5. **One story** of an existing kit component, with a `play` that asserts what it shows: with none, the part `stories`
   fails, and nothing proves that the chain works.
6. **Raise the step.** See `ui-lint` and `coverage` pass first, so that nothing this step added is frozen. Then set
   `step: 2` and run `ui-lint --update-baseline`: its diff adds only UI-K1, UI-K2, UI-C2 and UI-C8: the existing
   components with no proposal or contract, the screens with no matrix, the error codes with no state. The first change to a frozen screen writes its matrix.
7. **CI.** Add to the job `fast` the lines marked step 2, which install the test browser.

Close this as a change of its own: a change that touches a screen and the checks together fails by design (UI-D2). A
screen the user asked to cover comes next, with ui-feature, after this one is merged. To start before, branch from this
one, open the pull request into it, and run the checks with `UI_CHECK_BASE=<this branch>`.

**See each one reported:**

| Add | Rule |
|---|---|
| in the kit story, a button with no accessible name | UI-A1, part `stories` |
| a type edited by hand in `api_types` | UI-C6 |
| a new screen with no matrix | UI-C2, part `coverage` |
| a new error code in the contract, when it lists them | UI-C8, part `coverage` |
