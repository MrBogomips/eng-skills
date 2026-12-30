---
summary: Adds a component to a frontend's UI kit, or changes one, with an approved proposal, a written contract and a tested story for every variant, state and key.
---

# ui-kit

Adds a component to your kit, or changes how an existing one behaves. You get a short proposal to approve, a contract of
what the component does, and the component with a tested story for each entry of the contract.

## Why

A kit grows by near-duplicates: a second dialog appears because nobody looked for the first, or nobody could tell what
it covered. This skill looks first, asks a person before a component is born, and writes down its variants, states and
keyboard behavior before the code, so that the next change has something to be checked against.

## Use cases

### Add a component the kit lacks

- **Context:** a booking screen needs a date picker, and the kit has none.
- **Action:** ask for the component.
- **Result:** a proposal that names the closest component; once it is approved, the contract, then the component with a
  tested story for each entry.

### Change what a component does

- **Context:** the button needs a busy state, and its proposal was approved long ago.
- **Action:** ask for the new state.
- **Result:** the change is added to the proposal, which goes back to the approver; then the contract, the button and a story
  for the new state.

## Usage

Ask in your own words:

```text
We need a date picker in our components, we have none.
The button needs a busy state.
```

First you get the proposal, `ui/proposals/<component>.md`, which names the closest component you have. The work goes on
once the approver has filled `approved_by` and `approved_on` in that file: a yes in the chat is not enough. A fix that
changes no variant, state, prop or key needs no proposal.

## Configuration

`.ui-skills/ui-kit.md`, in its front matter. The file is committed with the project. `ui-setup` creates it; if it is
missing, this skill does:

| Setting | In the template | What it changes |
|---|---|---|
| `kit_type` | `own-kit` | `adopted-library` when the kit wraps a library |
| `kit_packages` | none | packages only the kit may import; needed with an adopted library |
| `kit_elements` | none | native elements a screen may not use, because the kit has a component for them |
| `kit_dir` | `src/kit` | where the components are |
| `kit_class_prefix` | `kit-` | how the kit's class names start; with a list, new components take the last |
| `contracts_dir`, `proposals_dir`, `patterns_dir` | `ui/contracts`, `ui/proposals`, `ui/patterns` | where the files above go |
| `kit_approver` | `interface-owner` | who approves a proposal: a role name to replace with yours, see [what counts as an approval](../../README.md#what-counts-as-an-approval) |

## Inputs and outputs

- **Settings files**: its own, `.ui-skills/ui-kit.md`, and `step` in `.ui-skills/ui-check.md`: at step 1 there are no
  contracts and no stories.
- **Proposal**: `ui/proposals/<component>.md`, written by the skill; the approver fills the two approval fields.
- **Contract**: `ui/contracts/<component>.md`, with variants, states and keyboard entries, each with its story.
- **Component and stories**: in the folder of the kit.
- **Code reference**: `ui/patterns/<pattern>.md`, the file and commit that show how your project builds that pattern. It is
  written in a later change of its own, once the code is on the branch of `base_ref`. Later components follow it.

## Requirements

- The checks installed by [`ui-setup`](../ui-setup/README.md). Contracts and stories need its step 2.

## Limitations

- The checks see that the approval fields are filled, not who filled them.
- A new component has no reference image until CI makes one and a person merges it.

## Related skills

- **Alternative**: [`ui-feature`](../ui-feature/README.md): when the kit already has the components a screen needs. When a
  screen needs a change to the kit, `ui-feature` follows this skill for that part, in the same change.
- **Pairs with**: [`ui-tokens`](../ui-tokens/README.md): when the component needs a value no token gives.
- **Pairs with**: [`ui-check`](../ui-check/README.md): runs the checks and reads their reports.
- **Pairs with**: [`ui-setup`](../ui-setup/README.md): installs the checks this skill relies on.
- **Reviewer**: [`ui-reviewer`](../../agents/ui-reviewer.md): looks for near-duplicate components and stories that prove nothing.
