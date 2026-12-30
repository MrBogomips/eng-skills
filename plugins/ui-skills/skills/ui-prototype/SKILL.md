---
name: ui-prototype
description: "Makes a throwaway prototype, clickable and grey, that settles one open question about a user flow before it is built: which order of steps, which way through, what to ask for. Use when the steps of a flow are undecided, when somebody wants to try, sketch or click through them first, and when the outcome of such a trial comes back to be recorded. On first use it creates `.ui-skills/ui-prototype.md`. Not for seeing how screens with known steps will look (ui-mockup), for building them (ui-feature), or for a kit component (ui-kit)."
---

# ui-prototype

First, run `node "${CLAUDE_SKILL_DIR}/../../scripts/record-run.mjs" start --skill ui-prototype`. If it prints a time, call the
same script when you stop, for whatever reason: `end --skill ui-prototype --started <that time> --outcome <outcome>`, where
the outcome is `ok` when the work was done or waits for the trial, `failed` when an error stopped it, `not_run` when
there was nothing to prototype or it could not start. If it prints nothing, there is no run to record.

A prototype answers one question and is then deleted. It looks unfinished on purpose: people who see the
application's colors judge the look, and take the page for the product.

`prototype_dir` is the setting in `.ui-skills/ui-prototype.md`. If the file is missing, create it from
[assets/tailoring.md](assets/tailoring.md) and tell the user. The file is committed with the project. When
`.ui-skills/ui-feature.md` holds the key, an earlier form, move the line with its value: the checks stop on a key set
twice. Install nothing else: a prototype needs no setup.

1. **Question.** Find in the request what is undecided and the two or three options worth trying; propose the options
   when it names only the doubt, and say that they are yours. When nothing is undecided there is nothing to prototype:
   say so, and go on with ui-mockup if the request asks to see the screens first, or with ui-feature if it asks for them built.
2. **Record.** One folder per question, `prototype_dir/<flow>/`. When one exists with the question still open, work on
   it; when its outcome is written, leave it and start another. Copy [assets/record.md](assets/record.md) there as
   `README.md` and fill it before the page. Who decides and when it ends come from the request or the project's files;
   otherwise they stay `open` and you ask for them in your reply. A name or a date of your own would pass for a
   commitment somebody made.
3. **Page.** `index.html` in the same folder, one file with its style and script inside, that opens with a double click.
   - Black, white and greys only, in borders, buttons and errors too, and in what the browser colors by itself, such as
     links and checkboxes. An error is told by its words.
   - Nothing of the application: no colors, tokens, components, style sheets or copied markup. This holds also when the
     request asks for the application's look: make it grey, and say why in your reply: ui-mockup draws the real look once the steps are decided.
   - Screens for the options and for the states that could change the answer, not for every state. At the top, the
     question and the word "prototype".
4. **Check.** Go through every option to the end in a browser, or say that you did not. When
   `.ui-skills/scripts/ui-check.mjs` exists, run it with `ui-lint`: it reports a page that loads a file of the
   application or the reverse (UI-C5), and a color that is not a grey (UI-C7). It does not see copied markup, colors set
   by the script or given by the browser, `lab`, `oklab` and `color()`, or a tint that is almost grey: look at those
   yourself. Scripts older than 0.3.0 (the version in `.ui-skills/scripts/lib/trace.mjs`; without that file they are
   older) do not check the prototype's page: then, as when there are no scripts, look at everything yourself, and offer
   ui-setup to update them.
5. **Hand over** the path of the page, the question, what to watch, and what is still `open`.

**When the outcome comes back**, write it in the record: what was chosen, or that nothing was, why, by whom and when. What
nobody said stays `open`. With no record in the repository, create it from what the request says, with no page, and say
that the prototype is not there. Then stop, unless the request asks for the real screens: they are new work, with
ui-feature, which deletes the folder with the first screen, once the state matrix that holds the outcome is approved.
When nothing will be built, propose to delete it.
