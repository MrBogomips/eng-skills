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

## Use cases

### Close a change

- **Context:** you changed the style of one page and want to know whether it is done.
- **Action:** ask to run the checks on what you changed.
- **Result:** the fast level on the parts the change reaches, with the rule and the place of each problem; the parts it
  skipped are listed as skipped.

### Approve new images

- **Context:** the slow level ends "not run" in CI, because a new component of the kit has no reference image.
- **Action:** ask what to do.
- **Result:** the pull request, or the link to open it, with the candidate images to review and merge first; then your
  branch is updated from its base and the level can run with them.

## How

### The two levels

| Level | When | What it checks |
|---|---|---|
| Fast | at every close; in full in CI on every pull request | settings, Storybook version, tokens, linter, style and boundary rules, types, contracts and states covered by stories, API types and error codes, the path of the change, code references, story tests with accessibility |
| Slow | in CI | builds, images of kit components and key pages, end-to-end flows with a page accessibility scan |

A part that a later step of the setup brings is listed as not installed. Rules and checks
are in the `references/` folder of each skill: UI-A and UI-D here, UI-T in `ui-tokens`, UI-K in `ui-kit`, UI-C in
`ui-feature`.

## Usage

Ask in your own words, or run the scripts yourself:

```text
Run the checks on what I changed.
level fast fails with UI-T3 on src/pages/PlotsPage.css. What do I do?
```

```sh
node .ui-skills/scripts/ui-check.mjs level fast --changed   # what the change reaches
node .ui-skills/scripts/ui-check.mjs level fast             # everything
node .ui-skills/scripts/ui-check.mjs                        # lists the single checks and their options
```

You get the outcome and the time of each part. The plugin's own checks name the rule and the place of each problem; the
linter, the type checker and the story tests print their own output. The exit status is 0 when it passed, 1 when it failed, 3 when it did not run and 2 for a wrong command.

## Configuration

`.ui-skills/ui-check.md`, in its front matter. A path that no part lists in its `when`, nor
`unchecked_paths`, makes the whole level run. `ui-setup` creates the file from the template. The file is committed with
the project.

| Setting | In the template | What it changes |
|---|---|---|
| `levels` | the parts of the template | the commands of each level, and the paths that make each one run |
| `changed_levels` | `[slow]` | levels that, on a pull request, run only what the change reaches |
| `integration_branch` | `main` | the branch where every level runs in full |
| `promotion_branches` | none | branches that a change enters only after a full run |
| `base_ref` | `origin/main` | what a change is compared with. The option `--base` wins, then the variable `UI_CHECK_BASE`, then this; code references ignore the variable |
| `protected_in_feature_changes` | checks, configuration, references | what a change to a screen may not touch |
| `level_budget_seconds` | `{fast: 120}` | above it, the level warns |
| `unchecked_paths` | documents and agent files | paths no check needs |
| `ci_only_levels` | `[slow]` | levels that do not run outside CI |
| `step` | `1` | the step of the setup; `ui-setup` raises it. Without the key, the checks take it as `3`, the last one |
| `storybook_major` | `11` | the major version of Storybook the checks accept |
| `source_dir`, `scan_dirs` | `src`, `[src, tests, .storybook]` | the application's code, and all the folders the style and boundary rules read |
| `import_aliases` | none | the import aliases of `tsconfig.json`, such as `{'@/': 'src/'}` |
| `violations_baseline`, `visual_dir`, `storybook_static_dir` | `ui/violations/baseline.json`, `ui/visual`, `storybook-static` | where the baseline, the reference images and the built Storybook are |
| `key_page_tag` | `key-page` | the tag of the page stories compared with a reference image |
| `visual_command` | a `pnpm exec playwright` command | how the images are compared; change it with another package manager |

## Inputs and outputs

- **Settings file**: `.ui-skills/ui-check.md`. The skill never creates it. When a full run finds a defect that a reduced run
  let through, the skill adds the path to the `when` of the part that found it, in a change of its own.
- **Baseline**: `ui/violations/baseline.json`, the violations that were there before the setup. They can only
  decrease, and so can inline rule disables and skipped tests. After fixing some, lower it in a change of its own, with
  `ui-check.mjs ui-lint --update-baseline`.
- **Reference images**: `ui/visual/`, made only in CI. When some are missing or differ, CI pushes candidates to
  `visual-references/<branch>`, for a person to review and merge.

## Requirements

- The checks installed by [`ui-setup`](../ui-setup/README.md).

## Limitations

- The scripts read the text of stories: whether an assertion passes is known only from the story tests, and whether it
  proves anything is for a reviewer to say.
- An error code of the API needs a state in some screen: the check cannot tell which one.
- The slow level does not run on your computer.

## Related skills

- **Pairs with**: [`ui-setup`](../ui-setup/README.md): installs the checks and updates their scripts.
- **Pairs with**: [`ui-tokens`](../ui-tokens/README.md): fixes what the token and style checks find.
- **Pairs with**: [`ui-kit`](../ui-kit/README.md): fixes what the checks find in a component.
- **Pairs with**: [`ui-feature`](../ui-feature/README.md): fixes what the checks find in a screen.
- **Reviewer**: [`ui-reviewer`](../../agents/ui-reviewer.md): offered on a pull request that adds kit components or states of
  a screen, or changes the levels or the CI workflows.
