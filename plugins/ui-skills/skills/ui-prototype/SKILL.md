---
name: ui-prototype
description: "Makes a throwaway prototype, clickable and grey, that settles one open question about a new user flow before it is built: which order of steps, which path, what to ask for. Use when a flow is new or its path is undecided, when somebody wants to try, sketch, mock up or click through a flow first, and when the outcome of such a trial comes back and has to be recorded. Works in any frontend project, with or without the plugin's checks. Not for the real screens, also after the trial (ui-feature), nor for a component of the kit (ui-kit)."
---

# ui-prototype

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-prototype`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-prototype --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done or waits for the trial, `failed` when an error stopped it, `not_run` when it
could not start. If it prints nothing, there is no run to record.

A prototype answers one question and is then deleted. It looks unfinished on purpose: people who see the
application's colors judge the look, and take the page for the product.

`prototype_dir` is the setting in `.ui-skills/ui-prototype.md`. If the file is missing, create it from
[assets/tailoring.md](assets/tailoring.md) and tell the user; when `.ui-skills/ui-feature.md` holds the key, an earlier
form, move the line with its value. Install nothing else: a prototype needs no setup.

1. **Question.** Find in the request what is undecided, and the two or three options worth trying. When nothing is
   undecided there is nothing to prototype: say so and go on with ui-feature.
2. **Record.** Copy [assets/record.md](assets/record.md) to `prototype_dir/<flow>/README.md` and fill it before the
   page: question, options, what to watch, who decides, when it ends. Take who decides and the end from the request.
   What it does not say stays `open`: never put a name or a date of your own; ask for them in your reply.
3. **Page.** `prototype_dir/<flow>/index.html`, one file with its style and script inside, that opens with a double
   click:
   - every option can be tried from the first screen, and started again;
   - screens for the paths and for the states that could change the answer, not for every state;
   - greys only, in the text, the borders and the errors too; nothing of the application in it: no colors, tokens,
     components, style sheets or copied markup;
   - invented data; nothing is sent, and nothing is kept after a reload;
   - a line at the top says that it is a prototype and which question it answers.
4. **Try it.** Go through every option to the end in a browser, or say that you did not. When
   `.ui-skills/scripts/ui-check.mjs` exists, run it with `ui-lint`: UI-C5 fails when the page uses the application, or
   the application the page.
5. **Hand over** the path of the page, the question, what to watch, and what is still `open`.

**When the outcome comes back**, write in the record what was chosen, why, by whom and when; what the request does not
say stays `open`. Leave the page as it is. The real screens are new work, with ui-feature on the path `new-flow`: it
moves the outcome into the state matrix and deletes the folder in the change that builds the first screen.
