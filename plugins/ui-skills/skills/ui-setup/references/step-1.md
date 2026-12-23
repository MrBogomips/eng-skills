# Step 1: tokens and lint

After it, `level fast` fails on a new hand-written value, a kit style overridden from a page, a native control where the
kit has one, a view that imports the data layer, or a new kit component nobody approved. What was there is frozen.

1. **Scripts.** Copy the check scripts, without `test/`, to `.ui-skills/scripts/`. Add `yaml` as a dev dependency.
2. **Tailoring.** In `.ui-skills/`, the files `ui-setup.md`, `ui-check.md`, `ui-tokens.md`, `ui-kit.md`,
   `ui-feature.md` and `ui-prototype.md`.
   - `kit_dir` is the folder that already holds the shared components, `features_dir` the one with the screens.
     Never move files to fit the template.
   - `kit_type` and `kit_packages`: the adopted library, or the unstyled primitives under a kit of the project's own.
   - `kit_class_prefix` takes a list: the class names the existing components really use and, last, one prefix for the
     new ones, such as `kit-`.
   - `kit_elements` lists the native elements the kit has a component for, such as `[button]`.
   - `primitive_token_prefixes`: the prefixes of the primitives you write in point 3.
   - `import_aliases` repeats the `paths` of `tsconfig.json`, as `{'@/': 'src/'}`.
   - `source_dir`, `scan_dirs`, `integration_branch`, and `base_ref`, a ref that resolves here.
   - In `protected_in_feature_changes` and in each `when`, change the paths the project keeps elsewhere and add its own.
     Leave those a later step creates, such as `.storybook/**`.
3. **Tokens.** From [../assets/terrazzo.config.ts](../assets/terrazzo.config.ts) and
   [../assets/tokens/](../assets/tokens/tokens.resolver.json), one DTCG source, with the themes the project has now:
   primitives for the values the project calls its own, and semantic tokens that alias them, named by role. Variables
   the project already uses keep their names and become aliases of the semantic tokens (`--accent:
   var(--color-action-primary-background)`), so no screen changes. Add a token only for a value whose role is clear
   from the code: the others stay frozen, and you list them. Declare the contrast pairs of the text tokens; a pair the
   project's own colors fail is left out and reported, never fixed here. Compile with `pnpm exec tz build`, import
   `tokens.css` before the project's own styles, and stage the output: the check compares it with git's index.
4. **Linter.** Keep the one the project has: put it in `run` and in `changed` of the part `lint`, and its configuration
   file in that part's `when` and in `protected_in_feature_changes`. With none, install
   [../assets/oxlintrc.json](../assets/oxlintrc.json) as `.oxlintrc.json`, and turn off a rule the existing code breaks
   rather than edit the code.
5. **Baseline.** `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`. Never leave a file out of
   `scan_dirs` to make the check pass. The baseline covers neither the linter nor `tsc`: when `tsc` already fails, do
   not fix the code here. Take its part out of the level, and say so in `open_choices` and in the reply.
6. **Where it runs.** `check` in `package.json` runs `node .ui-skills/scripts/ui-check.mjs level fast`; the project's
   `AGENTS.md` says to run it before a change is done, and that `ui/violations/` never changes together with a screen.
   In CI, the job `fast` of [../assets/ci/ui-checks.yml](../assets/ci/ui-checks.yml), without its lines marked step 2
   and with `integration_branch` under `push`. Added to a workflow the project has, it still needs the full history
   (`fetch-depth: 0`), `UI_CHECK_BASE`, and a cache written only from the integration branch. `pnpm/action-setup` reads
   the version from `packageManager` in `package.json`: add it when it is missing.

Run `level fast --changed` once too: it uses the `changed` commands, which the full level never tries.

**See each one reported:**

| Add | Rule |
|---|---|
| a hex color in a screen's style | UI-T3 |
| a primitive token in a screen's style | UI-T4 |
| in a screen's style, a selector on a class of the kit | UI-K6 |
| a native element of `kit_elements` in a screen; with an empty list, say it is not covered | UI-K8 |
| a new component file in `kit_dir` | UI-K1 |
| an import of `data_dir` from a view | UI-C4 |
