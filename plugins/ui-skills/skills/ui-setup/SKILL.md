---
name: ui-setup
description: "Sets up a React and TypeScript frontend so that coding agents keep it consistent, in three steps taken one at a time: tokens and lint with the existing violations frozen; Storybook, state matrices and API types; visual references and the slow level in CI. Use to start or continue the setup, to stop an interface from drifting, to update the installed check scripts, to record the frontend stack, or to describe an existing frontend (components, hand-written values, use of variables). Creates `.ui-skills/ui-setup.md`. Not for running the checks (ui-check) or building screens (ui-feature)."
metadata:
  minimum-model: Sonnet class or above
---

# ui-setup

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Written guidance alone does not stop an interface from drifting: the next change ignores it and nothing fails. The
setup puts each choice in a file a script reads, freezes what is already there, and makes a new violation fail.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target
project's root.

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

The step is the `step` key of `.ui-skills/ui-check.md`: with no file, start from step 1; otherwise do the one after it.
Take one step, even when the user asks for everything: each works without the next, and each is a pull request of its
own. Say what the following step would add.

The plugin covers React with TypeScript. On another framework, say so, give the survey and stop.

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
  Keep a newer version the project already has, and say it is not one the plugin proves.
- Each skill keeps its own tailoring file. Create the ones the step names from that skill's `assets/tailoring.md`, with
  the project's values, and keep the keys you do not know. A path that does not exist yet is fine: it is where the
  first file will go.
- What the project already has wins over a template: extend its linter, its tests and its CI workflow.
- Raise `step` last, rewrite the baseline, then run `node .ui-skills/scripts/ui-check.mjs level fast`.

## 4. Prove it and reply

A check nobody saw fail proves nothing. Add each violation the step's reference lists, one at a time, see the level
fail on it, and take it out again. The working tree must end as it was before.

Reply with: the step done and what it now stops, each with the rule; how many violations are frozen; what you saw
fail; checks that did not run and why; near-duplicates the survey showed (components, almost equal colors), for a
person to decide; the open choices; what the next step adds.

## 5. Update the scripts

Copy `ui-check/scripts/`, next to this skill's folder, without `test/`, over `.ui-skills/scripts/`. Run
`node .ui-skills/scripts/ui-check.mjs tailoring`, and add the keys and level parts of the new templates that the
project's files lack, keeping its values. Then run the fast level in full. This is a change of its own.
