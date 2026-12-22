---
name: ui-check
description: Installs and runs the two check levels of a frontend project - the fast level at every close, the slow level (visual regression, end-to-end and page accessibility) in CI - and reads their reports. Use when closing any frontend change, when a check fails or reports "not run", when visual references must be added or updated, when frozen violations must be lowered, or when the checks are to be installed. On first use it creates `.ui-skills/ui-check.md`. Not for writing the code that fixes a finding (ui-kit, ui-feature, ui-tokens).
---

# ui-check

Settings are in the front matter of `.ui-skills/ui-check.md`; the levels and their parts are its `levels` setting.
If a tailoring file keeps its settings in a fenced `yaml settings` block in the body, an earlier form, convert it
with `node .ui-skills/scripts/ui-check.mjs tailoring --convert`, which keeps every value, and tell the user. Keep
the keys you do not know.

**Install** (once, or when the plugin's scripts change): copy [scripts/](scripts/) without `test/` into the
project's `.ui-skills/scripts/`, create the tailoring from [assets/tailoring.md](assets/tailoring.md), add
`yaml`, `@playwright/test` and `@axe-core/playwright` as exact dev dependencies, create
`violations_baseline` with `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`, and point the
project's `check` script at `node .ui-skills/scripts/ui-check.mjs level fast`. Show the diff before writing.
In the project's CI, run the full fast level on every pull request and on the integration branch, and the slow
level on both; save CI caches (package store, browsers) only from runs on the integration branch, and only restore
them elsewhere (UI-D10). Fill `when` for each part from what it really reads: a path no part declares makes the
whole level run.
After copying new scripts, run `tailoring`: a file in an earlier form makes every check not run.

**Traces.** When `HARNESS_TRACE_DIR` names an absolute folder, every run of the scripts appends one event to
`ui-skills.jsonl` there: names, times and outcomes only. Without the variable nothing is written.

**Proportionate verification.** Size every run to the change, and say where the full one runs (UI-D8, UI-D9):
- before saying a change is done, run the fast level on what the change reaches:
  `node .ui-skills/scripts/ui-check.mjs level fast --changed`. CI runs the full fast level on the pull request;
  run `level fast` in full yourself when the change touches `.ui-skills/`, the toolchain or shared configuration;
- the slow level runs in CI only: on a pull request the parts the change reaches, on the integration branch every
  part. Skipped parts are listed as skipped, never as passed;
- when a full run finds a defect a reduced run let through, record the scope miss: add the path to the `when` of
  the part that found it, in a change of its own, with a test of the case (UI-D11). Judge any change to the
  selection on the traces of earlier runs, and revert it if it makes things worse.

**Reading a level.**
- Exit 1: fix the red part. Exit 3: a part did not run; it is not a pass. Say which and why.
- Never make a check pass by changing the check: no edits to the tailoring, the linter configuration, the
  baseline, thresholds or references in a feature change (UI-D2), no disables, no skipped tests.

**Visual references.** When CI reports new or changed stories without a reference, it pushes the
candidate images to `visual-references/<branch>`: tell the user to open that pull request, review the images
and merge it before the change. Never render references locally.

**Reviewer.** On a pull request that adds kit components or feature states, offer the `ui-reviewer` agent:
give it the diff base and the changed paths, not your own assessment.

**Baseline.** When the report says the baseline can be lowered, lower it in a change of its own.

Rules: [references/rules.md](references/rules.md). Checks: [references/checks.md](references/checks.md).
