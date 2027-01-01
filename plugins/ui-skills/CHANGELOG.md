# Changelog

All notable changes to this plugin. Versions follow semantic versioning; while the version is 0.x, a new minor
version may be incompatible.

## 0.4.6

### Changed

- `ui-reviewer` no longer fixes its model, which was Sonnet: it runs on the one your session uses, or on the one you set
  for subagents with `CLAUDE_CODE_SUBAGENT_MODEL`.
- The agent is yellow in Claude Code: it reads files and runs commands.
- The check scripts only report version 0.4.6 in their traces: you need not copy them again.

## 0.4.5

### Changed

- Every skill that creates a settings file says that the file is committed with the project, in its instructions and in
  its README. The README of `ui-check`, whose file `ui-setup` creates, says it too.
- The check scripts only report version 0.4.5 in their traces: you need not copy them again.

## 0.4.4

### Changed

- `ui-kit` and `ui-feature` send to `ui-tokens` when no token gives the value a style needs.
- `ui-feature` names the default folder of the prototypes, `prototypes/`.
- The check scripts only report version 0.4.4 in their traces: you need not copy them again.

## 0.4.3


### Changed

- `ui-mockup`: with more than one screen to judge, the page and the reply give a numbered list of them, with what to look
  at, the request each answers and whether it is new or changed. The page says whether it shows the product as it is or as
  proposed, and links to nothing published.
- The check scripts only report version 0.4.3 in their traces: you need not copy them again.

## 0.4.2

### Changed

- `ui-mockup` always gives the paths of the page and the images and asks its questions in the chat: it no longer looks
  for a tool that shows pages. Whether to review with one is your choice.
- The check scripts only report version 0.4.2 in their traces: you need not copy them again.

## 0.4.1

Corrections to `ui-mockup` from its first real use. The check scripts only report version 0.4.1 in their traces: you need
not copy them again.

### Fixed

- A `status.md` it creates says `State: in design`, one of the words a work folder allows.
- The images are checked against each other too, so that the data is the same along the path.
- The images are compressed, `mockup/` holds only the files its page uses, and a folder over 5 MB is said.

## 0.4.0

### Added

- `ui-mockup`: draws a screen or a whole path as it will look, with the project's own components, styles and texts and
  every state, as a page that clicks through and one image per screen and state, in the work folder's `mockup/`; nothing is built
  until it is approved. Three directions when the product has no style yet. Any technology, no setup.

### Changed

- `ui-feature` starts its state matrix from an approved mockup too, and `ui-prototype` sends the question of the look to
  `ui-mockup`.
- The check scripts report version 0.4.0 in their traces and check nothing new: you need not copy them again.

## 0.3.1

The instructions of `ui-setup` for updating the check scripts were wrong in 0.3.0. The checks themselves are the same:
with the scripts of 0.3.0 in your project, you do not need to copy them again.

### If you updated the scripts with 0.3.0

- **Look at what the baseline froze.** `ui-lint --update-baseline` freezes every violation it finds, not only those the
  new checks brought. With the update committed, put the baseline from before it back for a moment. Run this from the
  project's root, with the path your `violations_baseline` names:

  ```sh
  git show <commit before the update>:./ui/violations/baseline.json > ui/violations/baseline.json
  git diff -R ui/violations/baseline.json
  node .ui-skills/scripts/ui-check.mjs ui-lint
  node .ui-skills/scripts/ui-check.mjs coverage
  git restore ui/violations/baseline.json
  ```

  The diff shows which counts the update raised, by file and rule. For each of them the checks list every violation, the
  ones frozen before included. The entry 0.3.0 below says which findings are new because the checks changed. Correct the
  others, without the baseline in the same change: `diff` refuses it beside a screen (UI-D2). Once that is merged, lower
  the baseline with `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`, in a change of its own.
- **Move `prototype_dir`.** If `.ui-skills/ui-feature.md` still sets it, move the line to the front matter of
  `.ui-skills/ui-prototype.md`; if that file is missing, ask `ui-setup` to create it from its template. Left where it is,
  the key works; set in both files, `tailoring` fails and the checks that read the settings report "not run".

### Fixed

- `ui-setup`, when it updates the scripts: it checks that the baseline froze only the findings it listed, moves
  `prototype_dir`, counts API types that differ from their contract (UI-C6) among the findings that cannot be frozen, and
  corrects screens and state matrices in a change of their own, since `diff` refuses them beside the scripts (UI-D2).
- `ui-setup` goes on with a Storybook 11 later than 11.1.0, and says it is not proved.
- `ui-prototype` names what the color check is known not to see, and looks at the whole page itself when the project's
  scripts are older than 0.3.0.
- The READMEs of `ui-setup` and `ui-prototype`, and the entry 0.3.0 below, say what the checks really do.

## 0.3.0

Interface contract 0.5 (principles 0.5, taxonomy 0.7), checked against `filierai-hub` v0.4.0.

### Incompatible

The check scripts are a copy in your project: after updating the plugin, ask to update them ("The plugin has a new
version: update the check scripts"). `ui-setup` replaces the copy, adds the new settings and lists the new findings
before it freezes them.

- `coverage` and `diff` also read components and screens that are files directly in `kit_dir` or `features_dir`, which
  they ignored before. Freeze the existing ones with `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`, in
  a change of its own. A frozen screen still needs its state matrix the first time a change touches it.
- The scripts now read `kit_type`: `own-kit`, the default, or `adopted-library`. With `adopted-library`, `kit_packages`
  must name the packages of the library: without it, or with another `kit_type`, `ui-lint` reports "not run".
- `ui-lint` reports color names, such as `white`, where a color goes (UI-T3). Freeze the existing ones in the same way.
- `toolchain` fails when the Storybook preview does not set `a11y: { test: 'error' }` (UI-A1). It cannot be frozen: set it
  in `.storybook/preview`.
- `ui-lint` now checks prototypes: one that loads a file from outside `prototype_dir` is a violation (UI-C5), and so is a
  color that is not a grey (UI-C7). The other rules on code and style no longer apply there. Delete the prototypes whose
  trial is over, and freeze the findings of the others in the same way.
- UI-C5 also covers style sheets, tests and the files in the project's root that load a prototype.
- `prototype_dir` cannot be empty, nor the source folder or one that holds it: `ui-lint` then reports "not run".
- The key `prototype_dir` belongs to `.ui-skills/ui-prototype.md`, and new projects keep prototypes in `prototypes/`. Set
  in `.ui-skills/ui-feature.md`, it still works. Never set it in both: every check then reports "not run". `ui-prototype`
  and `ui-setup` move it for you.
- `coverage` asks for a state for every error code the API contract lists (UI-C8), once `.ui-skills/ui-setup.md` sets
  `api_contract` and, in `api_error_schema`, the schema that lists them. List in `api_errors_without_state` the codes no
  screen can meet, and freeze those of existing screens in the same way.
- The new part `references` fails for a recorded pattern reference that names a missing file, or a commit that the branch of
  `base_ref` does not have, such as one a squash merge dropped. It cannot be frozen: correct the reference.
- `coverage` and `diff` no longer count a folder of `kit_dir` or `features_dir` with no component in it: no `.tsx`, `.jsx`
  or capitalized `.js` file, and no script named after the folder. A screen written only in `page.js` is not seen.

### Added

- `references` check and rule UI-D12: the code recorded for a pattern exists, and its commit is in the history of the base
  branch. A file changed since that commit is a recommendation, not a failure. `ui-feature` now records the screen that
  realizes a pattern, as `ui-kit` does for components, in the folder that the new key `feature_patterns_dir` names, and
  both skills read the recorded code before they write.
- `ui-check.mjs token-list` prints the semantic tokens, the only ones a style may use.
- `toolchain` notes a Storybook version outside the range the plugin is proved with, 11.0.2 to 11.1.0.
- `ui-prototype` skill: one throwaway page in greys for one open question about a new flow, with a record of what to
  watch, who decides and when it ends. From step 2 of the setup, `ui-feature` moves the outcome into the
  state matrix and deletes the prototype.
- `ui-setup` skill: three steps taken one at a time (tokens and lint; Storybook, state matrices and API types; visual
  references and the slow level), a survey of an existing frontend, templates of the configuration files and a GitHub
  Actions workflow, and tailoring in `.ui-skills/ui-setup.md`.
- Steps: each part of a level may declare the `step` that brings it. A part above the project's `step` is reported as
  not installed. A tailoring without `step` runs every part, as before.
- `api-types` check and rule UI-C6: the committed types of the API equal those its contract generates.
- Rules UI-K7, only the kit imports the packages it is built on, and UI-K8, no native control where the kit has a
  component. They read the new optional keys `kit_packages` and `kit_elements`.
- `import_aliases`: boundaries are checked through the project's import aliases. `kit_class_prefix` may be a list.
- The baseline freezes existing components and screens with no proposal, contract or matrix. At step 1 a new kit
  component already needs an approved proposal.
- `visual-references.sh`, which renders the references and pushes them to a branch of their own, is now installed with
  the other scripts.
- Execution traces also cover the skills' own runs, when `HARNESS_TRACE_DIR` names an absolute folder.
- `{kit_dir}` and the other settings can be used in the `when` of a part, so that a reduced run follows the project's
  folders.

### Changed

- `ui-check` no longer installs the checks: `ui-setup` does.
- A component the baseline froze can get its contract with no proposal.
- `kit_class_prefix` may be `''` or `[]`, and then no selector counts as a kit style. Left blank, it still counts as
  missing.
- `ui-reviewer` runs on a Sonnet model with high effort. It finds the rule catalogs in the plugin, reviews changes to the
  levels and to their workflow, and asks for changes when a high or medium finding is open.

## 0.2.1

- The plugin lives in `plugins/ui-skills/` of the `MrBogomips/eng-skills` repository, with its history. The skills are
  unchanged.
- `PRINCIPLES.md` regenerated from `filierai-hub` 0.3.1; the principles are unchanged.

## 0.2.0

Follows suite contract 0.4, principles 0.5 and taxonomy 0.6 (filierai-hub 0.3.0).

### Incompatible

- Tailoring files keep the values scripts read in their YAML front matter. The earlier form, a fenced
  `yaml settings` block in the body, makes every check report "not run" until the file is converted with
  `node .ui-skills/scripts/ui-check.mjs tailoring --convert`, which moves the block into the front matter verbatim
  and keeps every value, comment and unknown key. Copy the new scripts into the project, then convert.

### Added

- `tailoring` check in the fast level, with rule UI-D7: every tailoring file keeps its settings in its front
  matter, and no key of the plugin's own is set by two files. Keys the plugin does not own are kept in the files and
  ignored by the scripts.
- Execution traces: when `HARNESS_TRACE_DIR` names an absolute folder, every run of the check scripts appends one
  event to `ui-skills.jsonl` there, with names, times and outcomes only. A level records its parts as phases.
  Without the variable nothing is written; a trace that cannot be written never changes the outcome of a check.
- Proportionate levels (rules UI-D8 to UI-D11, realizing patterns EFF-1, EFF-2, EFF-4, EFF-5 and EFF-6):
  - each part of a level may declare `when` (the paths that reach it) and `needs` (the parts it depends on); a
    level in `changed_levels` runs only the parts the change reaches, except on `integration_branch` and on a change
    going into one of `promotion_branches`, where it runs in full. An undeclared path, a change to `.ui-skills/` or
    a base that cannot be resolved runs every part. Skipped parts are reported as skipped, with where they run in
    full; `--full` and `--changed` force the depth;
  - `level fast --changed` runs each part on the changed files it accepts, through the part's `changed` command
    (`{files}`, `{base}`); `ui-lint <files>` scans only the given files against the baseline;
  - the installed CI restores caches everywhere and saves them only from runs on the integration branch.
- New tailoring keys of `ui-check`: `integration_branch`, `promotion_branches`, `changed_levels`, `unchecked_paths`,
  and `when`, `needs`, `changed`, `files` on each part. A tailoring without them runs every level in full, as
  before.

## 0.1.0

First release: the `ui-tokens`, `ui-kit`, `ui-feature` and `ui-check` skills, the `ui-reviewer` agent, the two
check levels and the trial project.
