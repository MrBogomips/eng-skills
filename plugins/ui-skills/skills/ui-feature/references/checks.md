---
checks:
  - id: coverage
    run: "node .ui-skills/scripts/ui-check.mjs coverage"
    rules: [UI-C2, UI-C3]
  - id: diff
    run: "node .ui-skills/scripts/ui-check.mjs diff"
    rules: [UI-C1, UI-C2]
  - id: ui-lint
    run: "node .ui-skills/scripts/ui-check.mjs ui-lint"
    rules: [UI-C4, UI-C5, UI-C7]
  - id: api-types
    run: "node .ui-skills/scripts/ui-check.mjs api-types"
    rules: [UI-C6]
  - id: stories
    run: "pnpm exec vitest run --project=storybook"
    rules: [UI-C3]
---

# ui-feature checks

Commands run from the project root. Exit status: 0 passed, 1 failed, 3 not run.

- `diff` compares the branch with its base (`base_ref`, or `--base <ref>`, or `UI_CHECK_BASE`): the path of each
  feature the change touches follows from the files, and must match the path its matrix declares. An unknown
  base is "not run".
- `coverage` checks that every feature has an approved matrix and that every row has a page story with an
  assertion. Screens the baseline froze are left alone until a change touches them: then `diff` asks for the matrix.
- `api-types` generates the types from `api_contract` into a temporary folder and compares them with `api_types`. A
  generator that fails is "not run".
