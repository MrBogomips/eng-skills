---
name: ui-mockup
description: "Draws a faithful mockup of a new or changed screen, or of a whole path, so that it is approved before it is built: the project's own components, styles and texts, every state, as a clickable page and one image per screen and state, in the work's `mockup/` folder. Use when somebody wants to see, mock up or approve how a screen will look before any code, or asks for design directions for a product that has no style yet. Any technology. Not for trying out a flow whose steps are undecided (ui-prototype, grey), nor for building the screen (ui-feature) or a component of the kit (ui-kit)."
metadata:
  minimum-model: Sonnet class or above
---

# ui-mockup

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-mockup`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-mockup --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done or waits for an approval, `failed` when an error stopped it, `not_run` when
it could not start. If it prints nothing, there is no run to record.

A mockup answers one question: is this the screen we want? So it looks like the product, and nothing of the product is
built until it has a yes. It needs no setup, and works whatever the product is written in. No source file changes and
nothing is installed: you write in the work folder's `mockup/`, and besides it only that folder's `status.md`.

**The work folder** is `<place>/changes/<name>/`: `<place>` is where the project's instruction files keep working
documents, or the project's root when they give none, and `<name>` is a short name for this piece of work, lowercase with
hyphens. When the work already has a `work/<name>/` or `design-<name>/` folder, write there; in a project with a
specification framework, in the folder of the change. Its `status.md` says where the work stands: with none, create it
from [assets/status.md](assets/status.md), whose first four lines keep that form; otherwise keep what it says about the
step under way true. `State:` is one of `in design`, `approved`, `in progress`, `closed`, `abandoned`, and nothing else.
A new one says `in design`, and the yes to a mockup does not change it.

1. **The product.** Read the design document and the plan when the folder has them, then the components, styles, texts
   and menu the product already has. With a style, draw in it. With none (no style sheet, theme or components that set a
   look), first draw the main screen in three directions that differ at a glance: `mockup/directions.html`, which
   switches between them, and `mockup/screens/direction-A.png` to `direction-C.png`. Ask which, with the one you
   recommend, and stop; then go on with points 2 to 4 in the chosen one only.
2. **The path.** Before drawing, read [assets/states.md](assets/states.md) and write `mockup/states.md` with its headings
   and columns, the questions included: ui-feature and the plan read it. One row per screen and state: where the user comes in from, the menu included, then empty, full, waiting, error, notices and a
   small window. A state you do not draw goes under `Not drawn`, with why: a gap nobody named passes for a choice. When the
   product has more than one language, draw in the user's, and check the longest one where a text may not fit.
3. **The page.** `mockup/index.html`, with what it needs inside `mockup/`: it opens with a double click, with no server,
   build or network. It clicks through the path from where the user comes in, and every row can be reached; a control
   that only switches states is marked as not part of the product. Take markup, styles and texts from the project's own
   files; list the texts you had to write under `New texts`. It says whether it shows the product as it is today or as
   proposed, and no link leads to the published product. With more than one screen to judge, it opens on a numbered list
   of them, and the path starts there: file or address, what to look at, which request it answers, new or changed. Data is invented and believable, never a real person's.
   Walk it in a browser from where the user comes in to every row, or say that you did not.
4. **The images.** One per row in `mockup/screens/`, `NN-<state>.png`, readable on a phone: no wider than the layout
   needs, and the small window at a phone's width. Open every image and compare it with its row, with the product and with
   the others: along the path the data tells one story, so what is chosen on one screen is chosen on the next. Fix and
   capture again. Compress the images and put in `mockup/` only the files the page uses; say the folder's size when it
   is over 5 MB. With nothing that can capture a page, deliver the page and say that the images are missing.
5. **Ask little.** Give the paths of the page and of the images in your reply, with the same numbered list, and there ask only what the project cannot
   answer, as numbered questions, each with what you recommend. How to review the mockup is the user's choice.
6. **Approval.** Stop. Only a yes from the user approves: then write who and when after `Approved:`. What they change,
   redraw and show again. Before changing an approved mockup, set `Approved:` back to `no`. Silence, or a request that
   already says to build, is not a yes to screens nobody has seen.
7. **Hand over** the approved images and `states.md`: ui-feature, or the plan of the work, starts from them. Where the
   plan and the mockup disagree, the plan wins. With ui-feature, the approval of the mockup does not fill the approval
   fields of the state matrix: those stay the approver's.
