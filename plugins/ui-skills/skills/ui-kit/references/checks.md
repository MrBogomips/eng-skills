---
checks:
  - id: coverage
    run: "node .ui-skills/scripts/ui-check.mjs coverage"
    rules: [UI-K1, UI-K2, UI-K3, UI-K4]
  - id: ui-lint
    run: "node .ui-skills/scripts/ui-check.mjs ui-lint"
    rules: [UI-K5, UI-K6, UI-K7, UI-K8]
  - id: stories
    run: "pnpm exec vitest run --project=storybook"
    rules: [UI-K3]
---

# ui-kit checks

Commands run from the project root. Exit status: 0 passed, 1 failed, 3 not run.

- At step 1 `coverage` checks only that each new kit component has an approved proposal. From step 2 it reads every contract: each variant and state needs a story whose `play` runs an `expect`, each
  keyboard entry a story that drives the keyboard, each component an approved proposal, each kit folder a
  contract. It reads the story files, it does not run them.
- `stories` runs the stories as tests in a browser; `coverage` alone does not prove the assertions pass.
- `node .ui-skills/scripts/ui-check.mjs references` checks the pattern references in `patterns_dir` (UI-D12, of ui-check). A
  recommendation in it does not fail the check.
