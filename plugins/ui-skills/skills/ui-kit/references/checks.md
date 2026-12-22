---
checks:
  - id: coverage
    run: "node .ui-skills/scripts/ui-check.mjs coverage"
    rules: [UI-K1, UI-K2, UI-K3, UI-K4]
  - id: ui-lint
    run: "node .ui-skills/scripts/ui-check.mjs ui-lint"
    rules: [UI-K5, UI-K6]
  - id: stories
    run: "pnpm exec vitest run --project=storybook"
    rules: [UI-K3]
---

# ui-kit checks

Commands run from the project root. Exit status: 0 passed, 1 failed, 3 not run.

- `coverage` reads every contract: each variant and state needs a story whose `play` runs an `expect`, each
  keyboard entry a story that drives the keyboard, each component an approved proposal, each kit folder a
  contract. It reads the story files, it does not run them.
- `stories` runs the stories as tests in a browser; `coverage` alone does not prove the assertions pass.
