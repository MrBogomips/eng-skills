---
name: ui-tokens
description: "Changes the design tokens of a frontend project that keeps them in the DTCG format - adding or changing a color, spacing, radius or theme value, adding a theme, or fixing a contrast failure - and keeps the compiled outputs and the token checks in step. Use when a visual choice changes, when a component needs a value no semantic token gives, or when the token check fails. On first use it creates `.ui-skills/ui-tokens.md`. Not for choosing the design itself."
---

# ui-tokens

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-tokens`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-tokens --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done, `failed` when an error stopped it, `not_run` when it could not start. If it
prints nothing, there is no run to record.

With no `.ui-skills/scripts/`, the checks are not installed: offer the ui-setup skill first, before any file.
When `ui-check.mjs` answers a command below with its usage text, the project's scripts are older than the plugin: go on
without that command, and offer ui-setup to update them.

Paths below are the settings in the front matter of `.ui-skills/ui-tokens.md`. If the file is missing, create it
from [assets/tailoring.md](assets/tailoring.md) with the paths the project uses, and tell the user. The file is
committed with the project. If its settings are in a fenced `yaml settings` block in the body, an earlier form, convert
it with `node .ui-skills/scripts/ui-check.mjs tailoring --convert`, which keeps every value, and tell the user. Keep the
keys you do not know.

1. Change only the token source (`tokens_resolver` and the files it references). Never edit `tokens_out`: it is
   rebuilt with `pnpm exec tz build`.
2. Components get **semantic** tokens: name them by role (`color.feedback.danger.text`), alias a primitive, and
   give them a value in every theme. A primitive token (`primitive_token_prefixes`) is never used in a style.
   `node .ui-skills/scripts/ui-check.mjs token-list` prints the semantic ones: look there before you add one.
3. A new text and background pair goes into the contrast pairs of the token linter's configuration. When a screen
   needs the token, make the token change first, on its own: `diff` fails a feature change that touches that
   configuration (UI-D2).
4. Rebuild and stage `tokens_out`: the check compares it with git's index. Then run the checks of [references/checks.md](references/checks.md), or the fast level on what
   the change reaches (`node .ui-skills/scripts/ui-check.mjs level fast --changed`): a token change reaches the
   tokens, the styles and the stories. CI runs the full fast level on the pull request. Rules:
   [references/rules.md](references/rules.md).

The token linter checks only the default theme of a resolver document: the `tokens` check lints each theme in
turn. Do not use the `core/required-type` lint rule: it does not see a `$type` inherited from the group.
