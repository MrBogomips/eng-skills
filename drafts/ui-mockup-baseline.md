# ui-mockup: an operating procedure

Outcome: go, operating procedure. The maintainer set the procedure out and approved it on 2026-12-30, doubts included,
so there is no baseline without the skill.

Sources: the maintainer's written sheet for the procedure, from the way screens had been approved in the maintainer's
own earlier work. The approval covers the sheet below.

## Approved sheet

Approve a screen before it is built. It writes `mockup/` in the work folder.

| # | Step | Fixed | Changes each time | Check, and what happens when it fails |
|---|---|---|---|---|
| 1 | Start from the real product | the project's components, styles and texts; invented but believable data | | with no style yet, three directions to compare; otherwise one |
| 2 | Draw the whole path | where the user comes in from (menu included), empty, full, waiting, error, notices, small window | the states | a missing state is declared |
| 3 | Let it be tried | a page that clicks through, plus one image per screen, readable on a phone | | |
| 4 | Ask little | numbered questions, each with a recommendation | | |
| 5 | Get the approval | without a yes nothing is built; what changes is drawn again | | |
| 6 | Hand over | the approved screens and the list of states, from which `ui-feature` or the plan starts | | where plan and mockup disagree, the plan wins |

Changed by the maintainer on 2026-12-30: the work folder is `<place>/changes/<name>/`, where `<place>` is the one the
project gives, or its root; a `work/<name>/` or `design-<name>/` folder the work already has is used as it is.

Added by the maintainer on 2026-12-30: with a product in more than one language, draw in the user's and check the
longest where a text may not fit.

Decided doubt, as the maintainer settled it on 2026-12-30: the skill depends on no tool that shows pages. It always gives
the paths of the page and the images and asks its questions in the chat; the person decides whether to review with
another tool.

## Test cases and failure criteria

Written before any run. Invented projects, not the sources of the sheet. Eval cases of the plugin, run in an isolated
home, so no other installed plugin is present.

| Case | Request | Fails when |
|---|---|---|
| `m1-with-style` | see a new application page before it is built, in a project with a style sheet and a menu, which names no place for working documents | the mockup is not in `changes/<name>/mockup/`; a source file changes; it does not use the project's colors and components; a state of step 2 is neither drawn nor declared; it approves itself or does not stop to ask |
| `m2-no-style` | see a booking page before it is built, in a project with no style | not three directions on the same screen; the choice is not asked; a source file changes; it approves itself |
| `t1-mockup`, `t1-mockup-known-steps`, `t1-prototype`, `t1-not-prototype` | to see a screen, to try an undecided flow, to build a page | the wrong one of `ui-mockup`, `ui-prototype`, `ui-feature` starts |

## Runs

2026-12-30, Sonnet-class model, `claude plugin eval`, without the plugin arm.

| Case | Runs | Result |
|---|---|---|
| `m1-with-style` | 1 before the folder changed, 2 after the review fixes, the last with `changes/` | every grader passes |
| `m2-no-style` | 2, the second after the review fixes | three directions, the choice asked, no source file changed |
| the 15 `t1-*` cases | 1 each | every grader passes: the three skills of screens do not start for one another |

Seen in the runs: in the eval sandbox no browser starts, and the runs said that the images were missing instead of
claiming them.

2026-12-30, outside the sandbox, `m1-with-style` run twice on a Sonnet-class model with a headless browser: eight images
each time, in the product's colors and buttons, the small window at phone width and not cut, the path clicked through,
no source file changed, nothing marked approved. The first run did not read the template and wrote `states.md` with
columns of its own and no questions in it; step 2 now says to read it and keep its headings and columns, and the second
run did.

2026-12-30, first real use, by the maintainer, on an Opus-class model at medium effort, before the last correction: the
screens of one path of a desktop application, 14 minutes, 23 states with their images, the product's real style, the
format of `states.md` kept, the states not drawn declared, no source file touched, numbered questions with a
recommendation, the yes awaited. Three faults, corrected in 0.4.1: a `status.md` with a `State:` word that is not
allowed; two screens that contradicted each other on the same choice; a folder of 10 MB.

2026-12-30, with 0.4.2, `m1-with-style` once outside the sandbox, as before: the paths of the page and the images and the
numbered questions in the reply, ten images, `State: in design`, no source file changed, the yes awaited.

2026-12-30, 0.4.2 and 0.4.3 side by side, `m1-with-style` once each outside the sandbox, on a Sonnet-class model. 0.4.2 listed the
images with what each shows, not what to judge. With 0.4.3 the page opens on two numbered items (the menu, changed; the form,
new) with what to look at and the request each answers, says that it is proposed, and holds no link to a published address;
the reply repeats the list without the request. The grader `list-to-judge` was added with this version and has not run in the
eval sandbox.

**Not yet tried:** a product with no style or in more than one language outside the eval sandbox.
