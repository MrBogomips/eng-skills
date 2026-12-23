---
checks:
  - id: coverage
    run: "node .ui-skills/scripts/ui-check.mjs coverage"
    rules: [UI-C2, UI-C3, UI-C8]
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

- `diff` compares the branch with its base (`base_ref`, or `--base <ref>`, or `UI_CHECK_BASE`). It fails a feature
  declared `composition` when the change touches the kit, its contracts or proposals, or a prototype; it does not
  compare the other two paths. An unknown base is "not run".
- `coverage` checks that every feature has an approved matrix and that every row has a page story with an
  assertion. Screens the baseline froze are left alone until a change touches them: then `diff` asks for the matrix.
- `coverage` also compares the error codes of `api_contract` with those in the `errors` of all the matrices together. It
  cannot tell which screen a code belongs to. Without `api_error_schema` it says that it did not compare them; a schema
  that lists no codes is "not run".
- `api-types` generates the types from `api_contract` into a temporary folder and compares them with `api_types`. A
  generator that fails is "not run".
- `node .ui-skills/scripts/ui-check.mjs references` checks the pattern references in `feature_patterns_dir` (UI-D12, of ui-check). A
  recommendation in it does not fail the check.
- A code that no screen can meet goes in `api_errors_without_state` of `.ui-skills/ui-setup.md`, in a change of its own.
