---
name: ui-kit
description: "Adds a component to the UI kit of a frontend project, or changes a kit component in a way its users notice - new variant, state, prop or keyboard behaviour. Use when a screen needs a reusable component the kit does not have, or when a kit component's contract must change. On first use it creates `.ui-skills/ui-kit.md`. Not for composing existing components into a page (ui-feature)."
---

# ui-kit

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-kit`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-kit --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done or waits for an approval, `failed` when an error stopped it, `not_run` when it could not start. If it
prints nothing, there is no run to record.

With no `.ui-skills/scripts/`, the checks are not installed: offer the ui-setup skill first, before any file.

Paths below are the settings in the front matter of `.ui-skills/ui-kit.md`. If the file is missing, create it
from [assets/tailoring.md](assets/tailoring.md), and tell the user. If its settings are in a fenced `yaml settings`
block in the body, an earlier form, convert it with `node .ui-skills/scripts/ui-check.mjs tailoring --convert`,
which keeps every value, and tell the user. Keep the keys you do not know.

When `step` in `.ui-skills/ui-check.md` is 1, there is no Storybook yet: search the kit by reading `kit_dir`, do point 2,
point 4 without stories and point 5, and say that contract and stories come with step 2 of the setup.

1. **Search the kit** with the official Storybook skill `component-docs`. If an existing component nearly fits,
   propose extending it.
2. **Proposal.** Write `proposals_dir/<id>.md` from [assets/proposal.md](assets/proposal.md), naming the closest
   component. Leave `approved_by` and `approved_on` empty: ask `kit_approver` and stop until they fill them.
   A yes in the chat does not fill them: name the file and the two fields.
3. **Contract before markup.** Write `contracts_dir/<id>.md` from [assets/contract.md](assets/contract.md). When a
   card in [references/patterns/](references/patterns/README.md) matches, its states and keyboard entries are
   the minimum. When `patterns_dir/<pattern>.md` exists, read the code it names, follow it, and cite it in your reply;
   if that file changed since the reference's commit, say so.
4. **Component and stories** in `kit_dir/<Component>/`, styles with semantic tokens only (`node .ui-skills/scripts/ui-check.mjs token-list` prints them) and class names that
   start with `kit_class_prefix`, the last one when it is a list. Write the stories with the official skill `write-stories`: one per contract
   entry, each with a `play` that asserts what the user sees; keyboard entries drive the keyboard.
5. **Checks:** run the fast level on what the change reaches (`node .ui-skills/scripts/ui-check.mjs level fast
   --changed`, or the commands of [references/checks.md](references/checks.md)) until it passes; CI runs it in
   full on the pull request. Rules: [references/rules.md](references/rules.md).
6. After the change reaches the default branch, record the reference in `patterns_dir/<pattern>.md` from
   [assets/pattern-reference.md](assets/pattern-reference.md), with that branch's commit. When the check `references`
   recommends it, look at the file again and update the reference.

A compatible fix to an existing component (no contract change) skips steps 1–3.
New kit stories have no visual reference: the slow level stays "not run" until the references pull request
that CI prepares is reviewed and merged.
