---
summary: Draws a faithful mockup of a screen or a whole path in the product's own look, with its states, so that it is approved before anything is built.
---

# ui-mockup

Shows how a screen or a whole path will look, in the product's own look, so that it is approved before anybody builds
it: a page that clicks through, one image per screen and state, and a list of what was drawn and approved.

## Why

A screen agreed in words is judged only once it is built, when changing it costs most, and the states nobody named are
decided by whoever writes the code. This skill draws the states, names any it left out and waits for a yes. It needs no
setup, works with any technology and changes no source file. When the product has no style yet, it first proposes three
directions.

## Use cases

### See a screen before the code

- **Context:** a library wants a page to renew loans, and the desk staff will use it every day.
- **Action:** ask to see how it will look before it is built.
- **Result:** the path from the menu to the confirmation, with the empty, waiting and error states, to open and approve.

### Choose a look

- **Context:** a new product has pages with no style at all.
- **Action:** ask how the first screen could look.
- **Result:** three directions on the same screen; the whole path follows in the one you choose.

## How

A yes from you in the conversation approves the mockup; a request to build is not one. Where the plan of the work and
the mockup disagree, the plan wins. See [what counts as an approval](../../README.md#what-counts-as-an-approval)
in the whole path.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Before we build it, show me how the loan renewal will look, errors included.
Change the confirmation: the new due date first. Then show me again.
```

## Inputs and outputs

- **Reads**: the project's components, styles, texts and menu, and the design or plan of the work when there is one.
- **Work folder**: `<place>/changes/<name>/`, where `<place>` is where your project keeps working documents, or its
  root when it says nothing. A `work/<name>/` or `design-<name>/` folder that the work already has is used as it is.
- **Page**: `mockup/index.html` there, with what it needs beside it: it opens with a double click, says whether it shows
  the product as it is or as proposed, and links to nothing published. With more than one screen to judge, it starts with
  a numbered list of them, which the reply repeats: where each is, what to look at, the request it answers, new or changed.
- **Images**: `mockup/screens/`, one per screen and state.
- **Directions**: `mockup/directions.html`, only when the product has no style yet: the main screen in three looks.
- **Status**: `status.md` of the work folder, created with `State: in design` when there is none.
- **List**: `mockup/states.md`: screens and states, what was not drawn and why, new texts, open questions, and who
  approved and when.

## Requirements

- A model of Sonnet class or above.
- Node.js only to record runs when the environment asks for traces.
- A browser to open the page. For the images, something in the session that can capture a page, such as a browser tool;
  without one you get the page only, and the skill says so.
- No setup, and any technology: nothing is installed in the project.

## Limitations

- The mockup is a drawing: it is not product code, its data is invented, and it opens with no server or network.
- Its page is apart from the product: check the built screen against the approved images.
- It changes no source file and builds nothing. An approval here does not fill the approval fields of the state matrix
  that `ui-feature` writes.

## Related skills

- **Before this one**: [`ui-prototype`](../ui-prototype/README.md): grey pages, when the steps of the flow are still undecided.
- **After this one**: [`ui-feature`](../ui-feature/README.md): builds the screen; its state matrix starts from the
  approved mockup.
