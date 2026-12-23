---
name: ui-check
description: "Runs the two check levels of a frontend project - the fast level at every close, the slow level (visual regression, end-to-end and page accessibility) in CI - and reads their reports. Use when closing any frontend change, when a check fails or reports 'not run', when visual references must be added or updated, or when frozen violations must be lowered. Not for installing the checks (ui-setup) or for writing the code that fixes a finding (ui-kit, ui-feature, ui-tokens)."
---

# ui-check

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-check`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-check --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done, `failed` when an error stopped it, `not_run` when it could not start. If it
prints nothing, there is no run to record.

Settings are in the front matter of `.ui-skills/ui-check.md`; the levels and their parts are its `levels` setting.
If a tailoring file keeps its settings in a fenced `yaml settings` block in the body, an earlier form, convert it
with `node .ui-skills/scripts/ui-check.mjs tailoring --convert`, which keeps every value, and tell the user. Keep
the keys you do not know.

**Not installed.** With no `.ui-skills/ui-check.md` or no `.ui-skills/scripts/`, use the ui-setup skill: it installs the
checks one step at a time. When the version in `.ui-skills/scripts/lib/trace.mjs` is lower than in this skill's
`scripts/lib/trace.mjs`, or the file is missing, use its section on updating the scripts, not the next step. `step` in the tailoring says where the project is; a
part of a later step is reported as not installed, which is neither a pass nor a failure: name it in the reply.

**Traces.** When `HARNESS_TRACE_DIR` names an absolute folder, every run of the scripts appends one event to
`ui-skills.jsonl` there: names, times and outcomes only. Without the variable nothing is written.

**Proportionate verification.** Size every run to the change, and say where the full one runs (UI-D8, UI-D9):
- before saying a change is done, run the fast level on what the change reaches:
  `node .ui-skills/scripts/ui-check.mjs level fast --changed`. CI runs the full fast level on the pull request;
  run `level fast` in full yourself when the change touches `.ui-skills/`, the toolchain or shared configuration;
- the slow level runs in CI only: on a pull request the parts the change reaches, on the integration branch every
  part. Skipped parts are listed as skipped, never as passed;
- when a full run finds a defect a reduced run let through, record the scope miss: add the path to the `when` of
  the part that found it, in a change of its own, with proof of the case (UI-D11): a run on a change to that
  path that lists the part as run, not skipped. With traces, compare the level's time and outcomes before and after, and
  revert the change if it makes things worse; without them, say the effect was not measured.

**Reading a level.**
- Exit 1: fix the red part with the skill that owns it: ui-tokens for tokens and raw values, ui-kit for the kit, ui-feature
  for screens and matrices. Exit 3: a part did not run; it is not a pass. Say which and why. Report the recommendations and warnings of a part that
  passed too.
- Never make a check pass by changing the check: no edits to the tailoring, the linter configuration, the
  baseline, thresholds or visual references in a feature change (UI-D2), no disables, no skipped tests.

**Visual references.** When CI reports new or changed stories without a reference, it pushes the
candidate images to `visual-references/<branch>` and opens a pull request, or prints the link to open it. Tell the user
to review the images and merge it first, then to update the change's branch from its base, so that the slow level runs
with them. Never render visual references locally.

**Reviewer.** On a pull request that adds kit components or feature states, or changes the levels in the tailoring or the CI
workflows, offer the `ui-reviewer` agent: give it the diff base, the changed paths and the design or API contract if
there is one, not your own assessment.

**Baseline.** When the report says the baseline can be lowered, do it in a change of its own: see `ui-lint` and
`coverage` pass, run `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`, which freezes whatever is there,
and check that its diff only removes or lowers counts.

Rules: [references/rules.md](references/rules.md). Checks: [references/checks.md](references/checks.md).
