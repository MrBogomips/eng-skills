---
summary: Builds or changes a screen from the UI kit's components, with a matrix of its states that a person approves and a tested story for each one.
---

# ui-feature

Builds a page, a form or a list from the components of your kit. You get a matrix of the states users can see, for a
person to approve, then the screen with a story that tests each state on simulated data.

## Why

The happy path gets built and shown. Loading, empty and error states are found later by users, and by then nobody
remembers whether they were decided or forgotten. This skill lists the states before the code, one for each error the API
declares for the screen's calls, and a state with no test fails the check.

## Use cases

### Build a page with every state

- **Context:** people must apply for a garden plot online, and the API can refuse a request for three reasons.
- **Action:** ask for the page.
- **Result:** a state matrix to approve, with a row for each error; then the page, with a tested story for each state.

### Build the flow that was tried

- **Context:** a prototype settled which step comes first.
- **Action:** say what was chosen and ask for the real screens.
- **Result:** the choice goes into the state matrix; once the matrix is approved, the first screen is built and the
  prototype's folder is deleted with it.

## Usage

Ask in your own words:

```text
Build the page where people apply for a garden plot: name, email and phone, then Send.
The list of requests needs a filter by status.
```

First you get the matrix, `ui/features/<screen>/states.md`. The work goes on once the approver has filled `approved_by`
and `approved_on` in that file: a yes in the chat is not enough. A change that alters no state needs no new approval.

## Configuration

`.ui-skills/ui-feature.md`, in its front matter. The file is committed with the project. `ui-setup` creates it; if it is
missing, this skill does, in a change of its own before the screen:

| Setting | In the template | What it changes |
|---|---|---|
| `features_dir` | `src/features` | where the screens are |
| `matrices_dir` | `ui/features` | where the matrices go |
| `feature_patterns_dir` | `ui/patterns` | where the code references go |
| `data_dir` | `src/data` | the data layer, which only containers may import |
| `container_suffix` | `.container.tsx` | how a container's file name ends |
| `feature_approver` | `frontend-owner` | who approves a matrix: a role name to replace with yours, see [what counts as an approval](../../README.md#what-counts-as-an-approval) |

## Inputs and outputs

- **Settings files**: its own, `.ui-skills/ui-feature.md`; it also reads `step` in `.ui-skills/ui-check.md`,
  `api_simulation` in `.ui-skills/ui-setup.md` and `prototype_dir` in `.ui-skills/ui-prototype.md`.
- **Prototype**: for a new flow, the records in `prototypes/`. When the steps are undecided and nobody tried them, the skill
  stops and sends you to `ui-prototype`. When the choice was made, it goes into the matrix, and the skill **deletes the
  prototype's folder** in the change that builds the first screen, once the matrix is approved. At step 1 of the setup there is no matrix, and
  the folder stays.
- **Approved mockup**: `mockup/states.md` of the work, when there is one: the matrix starts from it too. Where the plan of
  the work and the mockup disagree, the plan wins.
- **State matrix**: `ui/features/<screen>/states.md`, written by the skill; the approver fills the two approval
  fields. It has the states, the story of each, the API error codes it answers to, and whether the change only composes the
  kit, changes it, or opens a new flow.
- **Screen and page stories**: in the folder of the features, with the part that fetches data apart from the part that
  shows it.
- **Code reference**: `ui/patterns/<pattern>.md`, the file and commit that show how your project builds a page with remote
  data or a form. It is written in a later change of its own, once the code is on the branch of `base_ref`. Later screens
  follow it.

## Requirements

- The checks installed by [`ui-setup`](../ui-setup/README.md). The matrix and the stories need its step 2.

## Limitations

- The checks see that the approval fields are filled, not who filled them.
- Error codes are compared with the states only when `.ui-skills/ui-setup.md` names the API contract and the schema that
  lists its codes.
- The simulated data says how the screen reacts to the backend, not that the backend answers so.
- A screen older than the setup gets its matrix the first time a change touches it.

## Related skills

- **Before this one**: [`ui-prototype`](../ui-prototype/README.md): when the steps of the flow are still undecided.
- **Before this one**: [`ui-mockup`](../ui-mockup/README.md): when the look of the screen is to be approved before any code.
- **Alternative**: [`ui-kit`](../ui-kit/README.md): when the change is only to a component of the kit. When the screen needs a
  change to the kit, this skill follows `ui-kit` for that part, in the same change.
- **Pairs with**: [`ui-tokens`](../ui-tokens/README.md): when the screen needs a value no token gives.
- **Pairs with**: [`ui-check`](../ui-check/README.md): runs the checks and reads their reports.
- **Pairs with**: [`ui-setup`](../ui-setup/README.md): installs the checks this skill relies on.
- **Reviewer**: [`ui-reviewer`](../../agents/ui-reviewer.md): looks for missing states, views that know about data and stories that
  prove nothing.
