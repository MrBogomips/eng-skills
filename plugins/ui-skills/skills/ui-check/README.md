---
summary: Runs the checks of a frontend at the right size for each change, reads their reports, and keeps "did not run" apart from "passed".
---

# ui-check

Runs the two levels of checks that `ui-setup` installs: a fast one before a change is done, a slow one in CI. It reads the
report, says which part is red or did not run, and never makes a check pass by changing the check.

## Why

A check helps only while people run it and trust it. One that takes ten minutes is skipped, and one that did not start
but looks green is worse than none. Here each run is sized to the change, the full run stays in CI, and a part that did
not run is reported as such.

## Usage

Ask in your own words, or run the scripts yourself:

```text
Run the checks on what I changed.
level fast fails with UI-T3 on src/pages/PlotsPage.css. What do I do?
```

```sh
node .ui-skills/scripts/ui-check.mjs level fast --changed   # what the change reaches
node .ui-skills/scripts/ui-check.mjs level fast             # everything
node .ui-skills/scripts/ui-check.mjs                        # the single checks
```

You get a table with the outcome and the time of each part, and a finding with its rule and `path:line` for each
problem. The exit status is 0 when it passed, 1 when it failed, 3 when it did not run and 2 for a wrong command.

## Inputs and outputs

- **Baseline**: `ui/violations/baseline.json`, the violations that were there before the setup. They can only decrease.
- **Reference images**: `ui/visual/`, made only in CI. When some are missing or differ, CI pushes candidates to
  `visual-references/<branch>`, for a person to review and merge.

## Requirements

- The checks installed by [`ui-setup`](../ui-setup/README.md).

## Configuration

`.ui-skills/ui-check.md`, in its front matter. The settings you are most likely to change:

| Setting | Default | What it changes |
|---|---|---|
| `levels` | the parts of the template | the commands of each level, and the paths that make each one run |
| `changed_levels` | `[slow]` | levels that, on a pull request, run only what the change reaches |
| `integration_branch` | `main` | the branch where every level runs in full |
| `promotion_branches` | none | branches that a change enters only after a full run |
| `base_ref` | `origin/main` | what a change is compared with; `UI_CHECK_BASE` and `--base` win over it |
| `protected_in_feature_changes` | checks, configuration, references | what a change to a screen may not touch |
| `level_budget_seconds` | `{fast: 120}` | above it, the level warns |

## Limitations

- The scripts read the text of stories: whether an assertion passes is known only from the story tests, and whether it
  proves anything is for a reviewer to say.
- An error code of the API needs a state in some screen: the check cannot tell which one.
- The slow level does not run on your computer.

## The two levels

| Level | When | What it checks |
|---|---|---|
| Fast | at every close; in full in CI on every pull request | settings, Storybook version, tokens, linter, style and boundary rules, types, contracts and states covered by stories, API types and error codes, the path of the change, code references, story tests with accessibility |
| Slow | in CI | builds, images of kit components and key pages, end-to-end flows with a page accessibility scan |

A part that a later step of the setup brings is listed as not installed. The rules are in
[references/rules.md](references/rules.md), the single checks in [references/checks.md](references/checks.md).

## Related skills

- **Pairs with**: [`ui-setup`](../ui-setup/README.md): installs the checks and updates their scripts.
- **Pairs with**: [`ui-tokens`](../ui-tokens/README.md): fixes what the token and style checks find.
- **Pairs with**: [`ui-kit`](../ui-kit/README.md): fixes what the checks find in a component.
- **Pairs with**: [`ui-feature`](../ui-feature/README.md): fixes what the checks find in a screen.
