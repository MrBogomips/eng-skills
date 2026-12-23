# Step 1: tokens and lint

After it, a new hand-written value, a kit style overridden from a page, a native control where the kit has one, a view
that imports the data layer, or a new kit component nobody approved makes `level fast` fail. What was there is frozen.

1. **Scripts.** Copy `../../ui-check/scripts/`, without `test/`, to `.ui-skills/scripts/`. Add `yaml` as a dev
   dependency.
2. **Tailoring.** Create `ui-setup.md`, `ui-check.md`, `ui-tokens.md`, `ui-kit.md` and `ui-feature.md` in
   `.ui-skills/`, with `step: 1`.
   - `kit_dir` is the folder that already holds the shared components, `features_dir` the one with the screens.
     Never move files to fit the template.
   - `kit_class_prefix` takes a list: the class names the existing components really use.
   - `kit_elements` lists the native elements the kit has a component for, such as `[button]`.
   - `kit_packages` names the adopted library, or the unstyled primitives under a kit of the project's own.
   - `import_aliases` repeats the `paths` of `tsconfig.json`, as `{'@/': 'src/'}`.
   - Set `scan_dirs`, `integration_branch`, `base_ref` and the paths in `protected_in_feature_changes` and in each
     `when` to files the project has.
3. **Tokens.** From [../assets/terrazzo.config.ts](../assets/terrazzo.config.ts) and
   [../assets/tokens/](../assets/tokens/tokens.resolver.json), one DTCG source, with the themes the project has now:
   primitives for the values the project calls its own, and semantic tokens that alias them, named by role. Variables
   the project already uses keep their names and become aliases of the semantic tokens (`--accent:
   var(--color-action-primary-background)`), so no screen changes. Add a token only for a value whose role is clear
   from the code: the others stay frozen, and you list them. Declare the contrast pairs of the text tokens; a pair the
   project's own colors fail is left out and reported, never fixed here. Compile with `tz build`, import
   `tokens.css` before the project's own styles, and stage the output: the check compares it with git's index.
4. **Linter.** Keep the one the project has, as the `run` of the part `lint`. With none, use
   [../assets/oxlintrc.json](../assets/oxlintrc.json), and turn off a rule the existing code breaks rather than edit
   the code.
5. **Baseline.** `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`. Never leave a file out of
   `scan_dirs` to make the check pass.
6. **Where it runs.** `check` in `package.json` runs `node .ui-skills/scripts/ui-check.mjs level fast`; the project's
   `AGENTS.md` says to run it before a change is done, and that `ui/violations/` never changes together with a screen.
   In CI, the job `fast` of [../assets/ci/ui-checks.yml](../assets/ci/ui-checks.yml), without its lines marked step 2.

**See each one fail:** a raw color in a screen's style; a native control in a screen; a new component file in
`kit_dir`; an import of `data_dir` from a view.
