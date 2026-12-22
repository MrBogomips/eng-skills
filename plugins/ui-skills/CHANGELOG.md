# Changelog

All notable changes to this plugin. Versions follow semantic versioning; while the version is 0.x, a new minor
version may be incompatible.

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
