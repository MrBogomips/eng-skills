---
checks:
  - id: tokens
    run: "node .ui-skills/scripts/check-tokens.mjs"
    rules: [UI-T1, UI-T2]
  - id: ui-lint
    run: "node .ui-skills/scripts/ui-check.mjs ui-lint"
    rules: [UI-T3, UI-T4]
---

# ui-tokens checks

Commands run from the project root, with the scripts the skill copies into `.ui-skills/scripts/`. Exit status: 0
passed, 1 failed, 3 not run.

- `tokens` lints the tokens once per theme (the token linter reads only the default context of a resolver
  document), rebuilds the outputs and fails when they differ from the committed ones.
- `node .ui-skills/scripts/ui-check.mjs token-list` is no check: it prints the semantic tokens of the compiled style
  sheets, the only ones a style may use. It reads every `.css` file in `tokens_out`: keep
  other style sheets out of that folder.
- `ui-lint` finds raw values, inline styles and primitive tokens in the styles, against the frozen baseline.
