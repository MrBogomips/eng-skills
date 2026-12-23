---
checks:
  - id: fast-level
    run: "node .ui-skills/scripts/ui-check.mjs level fast"
    rules: [UI-D4, UI-D8, UI-D9]
  - id: slow-level
    run: "node .ui-skills/scripts/ui-check.mjs level slow"
    rules: [UI-D4, UI-D8]
  - id: tailoring
    run: "node .ui-skills/scripts/ui-check.mjs tailoring"
    rules: [UI-D7]
  - id: toolchain
    run: "node .ui-skills/scripts/ui-check.mjs toolchain"
    rules: [UI-D6, UI-A1]
  - id: ui-lint
    run: "node .ui-skills/scripts/ui-check.mjs ui-lint"
    rules: [UI-A1, UI-D3]
  - id: diff
    run: "node .ui-skills/scripts/ui-check.mjs diff"
    rules: [UI-D1, UI-D2]
  - id: references
    run: "node .ui-skills/scripts/ui-check.mjs references"
    rules: [UI-D12]
  - id: stories
    run: "pnpm exec vitest run --project=storybook"
    rules: [UI-A1]
  - id: visual
    run: "node .ui-skills/scripts/ui-check.mjs visual"
    rules: [UI-D1, UI-D5]
  - id: e2e
    run: "pnpm exec playwright test --project=e2e"
    rules: [UI-A2]
---

# ui-check checks

Commands run from the project root. Exit status: 0 passed, 1 failed, 3 not run, 2 wrong usage.

- **Step.** A part whose `step` is above the project's `step` is reported as not installed, with the step that
  brings it. A level with no part installed yet is not run.
- **Depth.** On the integration branch (`integration_branch`), and on a change going into a promotion branch, every
  level runs in full and blocks. Elsewhere a level in `changed_levels` runs only the parts the change reaches: a
  part with `when` runs when the change touches one of those paths, and pulls in the parts in its `needs`. A path
  that neither a `when` nor `unchecked_paths` lists, a change to `.ui-skills/`, or a base that cannot be resolved
  runs every part. `--full` and `--changed` force the depth. Skipped parts are reported as skipped, with where
  they run in full.
- **Changed mode** (`level fast --changed`): a part with `changed` runs that command instead of `run`, with
  `{files}` the changed files it accepts (`files`) and `{base}` the base of the change. When a changed file is
  outside `files`, such as a configuration file, the part runs in full. `ui-lint <files>` scans only those files
  against the baseline.
- **Fast level**, at every close, in changed mode; in full in CI on every pull request: form of the tailoring
  files, toolchain, tokens, the project's linter, `ui-lint`, types, `coverage`, `diff`, story tests with
  accessibility as an error, `references`. Budget: two minutes.
- **Slow level**, in CI only: builds, `visual` and `e2e`; on a pull request only the parts the change reaches, on
  the integration branch in full. Outside CI it is not run.
- `visual` compares kit stories and key pages with `visual_dir`. A story without a reference makes it not run.
  `visual --update` refuses to run unless the CI job for visual references sets `UI_VISUAL_REFERENCES=write`; it writes
  only missing references and those that differ beyond the comparison threshold, and removes references without
  a story.
- `references` reads the pattern references of the kit and of the screens. One that names a missing file or line, or a
  commit the branch of `base_ref` does not have, fails. A file that changed since its commit is a recommendation in a check
  that passes: look at the file, then update the reference. It is not run when the clone's history is cut. The
  commit is looked for in `base_ref`, also on a change into another branch. A file with no front matter is not read.
- `toolchain` compares Storybook with the major version the tailoring declares, and notes a version outside the range
  the plugin was proved with. It also fails when the Storybook preview does not make accessibility violations errors.
- `ui-lint --update-baseline` freezes the violations of the whole project and the components, screens and error
  codes nothing is written about yet. An incomplete contract or matrix is never frozen.
- `tailoring` fails on a tailoring file whose settings are not in its front matter, or on a key of the plugin's own
  that two files set.
  `tailoring --convert` moves a settings block of the earlier form into the front matter, verbatim.
- The parts of each level are listed in the tailoring (`levels`); every part reports in the format of the
  reviewer report, closed by the findings block with `source: check`.
