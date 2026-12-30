---
summary: Changes a frontend's design tokens - a color, a spacing, a theme, a contrast fix - in their one source, and rebuilds the compiled styles with the checks passing.
---

# ui-tokens

Changes a color, a spacing, a radius or a theme in the token files that define them, and rebuilds the style sheets that use
it. You get the new value in every theme, with the contrast of text and background checked in each.

## Why

"Make the green darker" ends up as an edit in five style sheets, and a dark theme with unreadable text. With design
tokens the value lives in one place, but only while nobody edits the generated files, and while each component uses the
token that says what the color is for. This skill keeps both true.

## Use cases

### Change a color everywhere

- **Context:** the brand green is too light, and many screens use it.
- **Action:** ask for a darker one.
- **Result:** the value changes in the token source, the style sheets are rebuilt, and the contrast of the declared pairs is
  checked in every theme.

### Add a value that no token gives

- **Context:** a screen needs a background color for a warning, and no token says "warning".
- **Action:** ask for the token.
- **Result:** a token named by its role, with a value in every theme, in a change of its own before the screen that uses it.

## Usage

Ask in your own words:

```text
Make our brand green a bit darker everywhere.
Add a dark theme.
The contrast of the muted text is too low.
```

You get the changed token source, the rebuilt outputs and the result of the token checks. To see the tokens a style may
use, run:

```sh
node .ui-skills/scripts/ui-check.mjs token-list
```

## Configuration

`.ui-skills/ui-tokens.md`, in its front matter. The file is committed with the project. `ui-setup` creates it; if it is
missing, this skill does:

| Setting | In the template | What it changes |
|---|---|---|
| `tokens_tool` | `terrazzo` | the name of the compiler, for people and agents: no script reads it |
| `tokens_resolver` | `tokens/tokens.resolver.json` | where the checks find the source; keep it equal to `tokens` in `terrazzo.config.ts` |
| `tokens_out` | `src/tokens` | where the checks find the compiled files; keep it equal to `outDir` in `terrazzo.config.ts` |
| `primitive_token_prefixes` | `[color-palette-, space-scale-]` | tokens that only other tokens may use |

## Inputs and outputs

- **Settings file**: `.ui-skills/ui-tokens.md`.
- **Source**: the token files, in the Design Tokens Community Group (DTCG) format, in `tokens/`.
- **Outputs**: `src/tokens/`, compiled by Terrazzo and committed. Never edit them by hand: the check compares them with the source.
- **Contrast pairs**: in `terrazzo.config.ts`, where the skill adds each new pair of text and background.

## Requirements

- The checks and the token tool installed by [`ui-setup`](../ui-setup/README.md), step 1.

## Limitations

- Terrazzo is the only compiler the checks support.
- Contrast is checked for the pairs of text and background listed in `terrazzo.config.ts`: a pair nobody listed is not.
- It does not choose the design.

## Related skills

- **Pairs with**: [`ui-kit`](../ui-kit/README.md): when a component needs a value no token gives.
- **Pairs with**: [`ui-feature`](../ui-feature/README.md): when a screen needs a value no token gives.
- **Pairs with**: [`ui-check`](../ui-check/README.md): runs the checks and reads their reports.
- **Pairs with**: [`ui-setup`](../ui-setup/README.md): brings the tokens into an existing project.
- **Reviewer**: [`ui-reviewer`](../../agents/ui-reviewer.md): applies the rules of this skill to a change.
