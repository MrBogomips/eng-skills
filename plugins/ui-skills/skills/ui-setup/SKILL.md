---
name: ui-setup
description: "Sets up a React and TypeScript frontend, one step at a time, so that coding agents keep it consistent: design tokens and lint with the existing violations frozen, Storybook with state matrices and API types, visual references in CI. Use when screens become inconsistent or every page brings another button or color, to add Storybook or visual regression tests, to go on with the setup, to update the installed check scripts, or to describe an existing frontend (components, hand-written values, use of variables). Not for running the checks or fixing a failed one (ui-check)."
metadata:
  minimum-model: Sonnet class or above
---

# ui-setup

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Written guidance alone does not stop an interface from drifting: the next change ignores it and nothing fails. The
setup puts each choice in a file a script reads, freezes what is already there, and makes a new violation fail.

A path to one of the skill's own files is relative to the file that names it; every other path is relative to the target
project's root. The check scripts to install are in `${CLAUDE_SKILL_DIR}/../ui-check/scripts/`.

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-setup`. If it prints a time, call
the same script when you stop, for whatever reason: `end --skill ui-setup --started <that time> --outcome <outcome>
--mode <mode>`. The outcome is `ok` when the work was done, `failed` when an error stopped it, `not_run` when it could
not start. The mode is `survey`, `update` or `step-1`, `step-2`, `step-3`. If it prints nothing, there is no run to record.

| The request | Do |
|---|---|
| Describe the frontend as it is | section 1 only |
| Set the project up, or go on with the setup | sections 1 to 4, for **one** step |
| New version of the plugin | section 5 |

## 1. Survey

Run `node "${CLAUDE_SKILL_DIR}/scripts/survey.mjs"`, with `--source <folder>` when the code is not in `src`. Read the
files behind its counts before you build on them. When a description is all the user asked for, reply with the report
as it is, whole, and stop. You may add under it, as **Seen while reading**, facts the script cannot count, each with
its `path:line`. A survey has no judgement, no severity and no advice.

## 2. Choices

The project's step is the `step` key of `.ui-skills/ui-check.md`, and only of that file. With no file, start from step 1.
With a file and no key, the scripts take it as 3. Check that the step it names is complete: its files and the baseline
exist, and `level fast` passes. If not, finish it; if it is, do the one after it. After step 3 the setup is complete: say
so and stop.

Take one step, even when the user asks for everything: each works without the next, and each is a pull request of its
own. Say what the following step would add.

The plugin covers React with TypeScript. On another framework, or in plain JavaScript, say so, give the survey and stop.
Steps 2 and 3 use Vite: with another bundler, do step 1 only and say why. The commands use pnpm: with another package
manager, change them in `levels`, in `visual_command` and in the workflow.

Take from the repository what it shows. Ask once, in one question, only for what it cannot: whether the kit is the
project's own or an adopted library, and who approves kit components and screens. With nobody to ask, use what the
code shows, and list each such choice in `open_choices` and in the reply. A person's name in the repository may be
the approver you propose; never fill an approval yourself.

A choice that a later change would find hard to undo (an adopted library, how API types are made) is a decision to
record: offer it to the `adr` skill when it is installed, and set `decisions_dir` to the project's register. With no
register, it stays in `open_choices`. Never start a register of your own.

## 3. Do the step

| Step | Brings | Read |
|---|---|---|
| 1 | tokens, lint, boundaries, frozen violations | [references/step-1.md](references/step-1.md) |
| 2 | Storybook, state matrices, API types and simulated data | [references/step-2.md](references/step-2.md) |
| 3 | visual references, end-to-end flows, slow level | [references/step-3.md](references/step-3.md) |

What holds in every step:

- Work on a branch of its own, with nothing else in it. Screens keep looking and working as they did.
- Install the versions in [assets/versions.json](assets/versions.json), exact: the plugin's CI proves them together.
  Keep a newer version the project already has, and say it is not one the plugin proves. Storybook is the exception:
  the check `toolchain` fails on a major version other than `storybook_major`. With an older major, ask before you
  upgrade; with a newer major, or with nobody to ask, stop before step 2 and say so. Within the major, the plugin is
  proved from 11.0.2 to 11.1.0: with a later version go on, and say it is not proved.
- Each skill keeps its own tailoring file. The file is committed with the project. Create the ones that are missing from
  that skill's `assets/tailoring.md`, with the project's values; in one that exists, keep the values and the keys you do
  not know. A key set in two files stops the checks: where another file already holds it, move it. A path that does not
  exist yet is fine: it is where the first file will go.
- What the project already has wins over a template: extend its linter, its tests and its CI workflow. Show
  the workflow's diff in the reply.
- Close with `node .ui-skills/scripts/ui-check.mjs level fast`, then commit the step on its branch.

## 4. Prove it and reply

A check nobody saw fail proves nothing. With the step committed, add each violation its reference lists, one at a time,
see the rule named there reported, and take it out again. A red level is not enough: on this branch `diff` also fails
(UI-D2) for any change to a screen. End with an empty `git status`.

Reply with: the step done and what it now stops, each with the rule; how many violations are frozen; what you saw
fail; checks that did not run and why; styles the checks do not read (Sass, Less, utility classes, CSS in JavaScript),
when the survey shows any; what the step wrote outside the frontend, such as `AGENTS.md`, the CI workflow or skills;
near-duplicates the survey showed (components, almost equal colors), for a person to decide; the open choices; what the
next step adds.

## 5. Update the scripts

A change of its own:

1. Note which parts the fast level runs now. Replace the folder `.ui-skills/scripts/` with the plugin's, without `test/`.
2. Run `node .ui-skills/scripts/ui-check.mjs tailoring`, which checks only the form. Then compare each file with its
   template, add the keys and level parts it lacks and keep the project's values. Create `ui-setup.md` and
   `ui-prototype.md` if they are missing. When `ui-feature.md` holds `prototype_dir`, move its value to
   `ui-prototype.md` and delete the line: a key set in two files stops the checks.
   Two exceptions: never copy `step`, write the one that matches what is installed (3 when the slow level is there); and
   leave the part `api-types` out while `api_contract` is null. When the contract lists its error codes (an `enum`, or
   constants), set `api_error_schema` too, as step 2 says: left null, `coverage` does not compare them.
3. Run the fast level in full: no part that ran before may be missing. When it fails on code nobody changed, the new
   scripts check more than the old ones. Compare with `${CLAUDE_SKILL_DIR}/../../CHANGELOG.md`, list the new findings for
   the user, and freeze them with `node .ui-skills/scripts/ui-check.mjs ui-lint --update-baseline`. The command freezes
   everything it finds: check that the baseline's diff adds only the findings you listed. It cannot freeze four: a
   pattern reference that no longer holds (UI-D12), a preview that does not make accessibility an error (UI-A1), API
   types that differ from their contract (UI-C6) and a matrix with an error code the contract does not have (UI-C8).
   Correct these, and any other finding you did not list, with the user's agreement: in this change, except in a screen
   or a state matrix. Those go in a change of their own, merged before this one, because `diff` fails when they change
   together with the scripts or the baseline (UI-D2).
