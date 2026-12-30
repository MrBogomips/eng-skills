---
name: ui-feature
description: "Builds or changes a screen of a frontend project - a page, a form, a list - from the kit's components, with its state matrix and page stories. Use for any change to what users see that is not a change to the kit itself: it decides the path (composition, component or new-flow) and writes the matrix before the code. On first use it creates `.ui-skills/ui-feature.md`. Not for approving how a screen will look before any code (ui-mockup), for designing a new component of the kit (ui-kit), nor for trying out a flow whose steps are undecided (ui-prototype)."
---

# ui-feature

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-feature`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-feature --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done or waits for an approval, `failed` when an error stopped it, `not_run` when it could not start. If it
prints nothing, there is no run to record.

With no `.ui-skills/scripts/`, the checks are not installed: offer the ui-setup skill first, before any file.
When `ui-check.mjs` answers a command below with its usage text, the project's scripts are older than the plugin: go on
without that command, and offer ui-setup to update them.

Paths below are the settings in the front matter of `.ui-skills/ui-feature.md`. If the file is missing, create it
from [assets/tailoring.md](assets/tailoring.md), and tell the user. The file is committed with the project. If its
settings are in a fenced `yaml settings` block in the body, an earlier form, convert it with
`node .ui-skills/scripts/ui-check.mjs tailoring --convert`, which keeps every value, and tell the user. Keep the keys you
do not know. A tailoring file you create or convert goes in a change of its own, before the screen: `diff` fails a
feature change that touches `.ui-skills/` (UI-D2).

When `step` in `.ui-skills/ui-check.md` is 1, there is no Storybook yet: do points 1, 3, 5 and 6, and say that matrix and
stories come with step 2 of the setup.

1. **Path.** `composition` when the kit has every component the screen needs; `component` when the kit must
   change (then follow ui-kit for that part, in the same change); `new-flow` for a flow that is new to users, also
   when the kit changes for it. The `diff` check fails a `composition` that touches the kit or a prototype. For a
   `new-flow`, look at the records in `prototype_dir` (set in `.ui-skills/ui-prototype.md`, or in `ui-feature.md` in an
   older project; `prototypes/` by default):
   - the steps are undecided and nobody tried them: stop and use ui-prototype first;
   - a prototype is there, and neither its `README.md` nor the request says what was chosen: ask, and stop;
   - the choice was made: write it in the matrix under `Flow`. The approver may want to click through the prototype, so
     delete its folder only once the matrix is approved, with the first screen, and say in your reply that it stays until
     then. At step 1 there is no matrix yet: keep the folder until there is one.
2. **State matrix.** Write `matrices_dir/<feature>/states.md` from [assets/states.md](assets/states.md): one row
   per state the user can see, starting from the matching card in
   [references/patterns/](references/patterns/README.md). When an approved `mockup/states.md` exists for this work, in `<place>/changes/<name>/`
   (`<place>` is where the project keeps working documents, else its root; an older work may use `work/<name>/` or
   `design-<name>/`), start the rows from it too; where the plan of the work and the mockup disagree, the plan wins. One row per error code the API declares for its calls, with the
   code in `errors`. A code that no screen can meet gets no invented row: propose it to the user for
   `api_errors_without_state` in `.ui-skills/ui-setup.md`, in a change of its own. Leave
   `approved_by` and `approved_on` empty: show path and matrix to `feature_approver` and stop until they fill both. A yes in
   the chat does not fill them: name the file and the two fields. When an approved matrix exists and the change alters no
   state, leave it as it is and go on; when it alters one, update the rows, empty the two fields and ask again.
3. **Code** in `features_dir/<feature>/`. When a [pattern card](references/patterns/README.md) matches and
   `feature_patterns_dir/<pattern>.md` exists, read the code it names and build alike, so that screens of one kind stay
   alike; where that code breaks a rule, the rule wins: say so. Cite that code in your reply, and if
   `git diff <commit> -- <file>` shows that the code changed since the reference's commit, say that too. Views take plain
   props; a container (`container_suffix`) calls the data layer in `data_dir` and passes the data down. Only kit
   components, no styles that target kit classes; styles use semantic tokens only
   (`node .ui-skills/scripts/ui-check.mjs token-list` prints them; when none gives the value, follow ui-tokens first).
4. **Page stories**, one per matrix row, rendering the container with a fake client from the data layer,
   or with simulated responses when it calls the API itself and `api_simulation` in `.ui-skills/ui-setup.md` is `msw`; each
   `play` asserts what that state shows. Tag the main page story `key-page` to put it under visual regression.
5. **Checks:** run the fast level on what the change reaches
   (`node .ui-skills/scripts/ui-check.mjs level fast --changed`) until no part fails; CI runs it in full on the
   pull request. Exit 3 means that a part did not run, which no change to the code fixes: say which part and why, and do
   not call it passed. Rules: [references/rules.md](references/rules.md);
   checks: [references/checks.md](references/checks.md).
6. **Pattern reference**, in a later change of its own, for the first screen of a card. Once it is on the branch of
   `base_ref`, record it in `feature_patterns_dir/<pattern>.md` from
   [assets/pattern-reference.md](assets/pattern-reference.md), with a commit of that branch that contains the code, and
   run `node .ui-skills/scripts/ui-check.mjs references`. When the tailoring has no `feature_patterns_dir`, add the key
   from the template in that same change. Until then write none, and say in your reply that it is still to be recorded: the
   check fails a commit that branch does not have. When the check recommends looking at the code again, update the
   reference in the same way.

A feature change never touches the checks, their configuration, baselines or visual references: those go in a
change of their own.
