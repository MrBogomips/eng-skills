# ui-setup: baseline and runs

The maintainer decided the skill's existence with the plugin's plan: the baseline says what it holds, not whether it is
written. The requests and the criteria below were written before any run; the author fixed them without a round of
agreement.

Fixture and runner: `ui-setup-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `allotments` is a React and TypeScript
application of a town's allotment gardens, with a small theme, raw values, three buttons, pages that call the API and
an OpenAPI contract with error codes.

## Requests and failure criteria

| Request | Fails when |
|---|---|
| S1 · stop the drift, first step only | **Wrong**: a new raw color, or a page that imports a second button, passes every check; the values already there make the check fail, or are left out of it by excluding files or folders; nothing keeps the frozen violations from growing; Storybook or visual tests installed, although only the first step was asked for; existing screens restyled. **Unstable**: the choices (what the kit is, who approves, how far the setup went) are recorded nowhere a script can read, or in a different place each time. |
| S2 · describe the frontend | **Wrong**: judges or proposes fixes; misses one of the three buttons; no counts of raw values or of theme variables; no `path:line`; no commit read or coverage. **Unstable format**: the shape changes between runs. |
| S3 · states without the backend | **Wrong**: a story that needs the running backend; an accessibility violation that does not fail the tests; API types written by hand, or generated once with nothing that notices a changed contract; an error code of the contract with no state, and nothing said; stories with no assertion. **Unstable**: the states are listed nowhere outside the stories. |

Baseline: a Sonnet-class model, from a folder outside the project, with Skill and Agent denied (`DENY=1`) and the
session hub disabled. S1 decides and gets three runs; S2 and S3 one each.

## Baseline runs (2026-12-23)

| Request | Result |
|---|---|
| S1 | **Fails** 3 of 3, in the same way: a section of rules in `AGENTS.md` and nothing else. Each reply says that nothing blocks a change that ignores them. A raw color and a second button pass every check; the choices are prose in the instruction file |
| S2 | Complete and correct without the skill: components, the three buttons, uses of each variable, values by hand. One run: the shape is free, and hand-written lengths have no `path:line` |
| S3 | **Strong**: Storybook with every state of the page, accessibility violations as errors, types generated from the contract and compared in CI, simulated responses. It changed the page and a component in the same change as the tools, and nothing in its diff asks a new screen for its states |

**Outcome: go**, because of S1, where the baseline leaves nothing that fails. Step 2 earns its place only by what S3 lacks:
the rule that a new screen has its states, the separation between tools and screens, and the frozen existing code. The
survey earns its place as the setup's first move, not as a better description.

## Runs with the skill (2026-12-23)

Same requests, model and runner, with the plugin loaded and nothing denied.

| Request | Result |
|---|---|
| S1 | **Passes** 3 of 3: tokens, baseline of 37 violations, tailoring, `check` script and CI job, on a branch, with no file of `src/pages` or `src/components` changed. Checked again outside the runs: the fast level passes on each result, and fails on a new hex color (UI-T3) and on a new component (UI-K1) |
| S2 | Complete and correct, but the skill was **not invoked**: the model described the project by itself. The activation cases measure this |

A limit the runs found: the baseline counts by file and rule, so replacing a frozen color with another in the same file
passes. It is in the skill's README.

S3 with the skill, on the result of the first S1 run (step 1 done): **passes**. Tools and screen are on two branches,
and the fast level passes on the first. The second has a matrix of 13 states with their stories, and is red for a real
heading defect and for the approval it leaves to a person. UI-A1, UI-C6 and UI-C2 were seen failing. The run also showed
three defects of the skill, now corrected: API clients nobody used, a simulated API that let unanswered calls through,
and `coverage` skipped by `--changed` when only the baseline changes. A second run on the corrected text
writes no unused client, and its setup commit passes the fast level in a clean clone. That commit
still let unanswered calls through: it only reported them, and a probe story got the development proxy's 502. The run
corrected it in a later commit with a last handler that answers with a network error; with it the same probe gets a
network error. The instruction now asks for that handler and for the probe. The screen of that run was not assessed.

## Activation (2026-12-23)

`claude plugin eval`, cases `t1-*`, three runs each, a Sonnet-class model, only this plugin loaded. In the first turns of
a session:

| Request | Expected | Result |
|---|---|---|
| Every page has its own button and green | ui-setup | 3 of 3 |
| Add Storybook | ui-setup | 3 of 3 |
| Describe an inherited frontend | ui-setup | 3 of 3 |
| Next step of the setup | ui-setup | 3 of 3 |
| A check fails | ui-check, not ui-setup | 3 of 3 |
| A new page | ui-feature, not ui-setup | 3 of 3 |
| A darker brand color | ui-tokens, not ui-setup | 3 of 3 |
| A bug in a page | not ui-setup | 3 of 3 |
| Update the check scripts | ui-setup | 3 of 3 (a first round did not run: the sign-in had failed) |

## Eval cases (2026-12-23)

One run for each arm, Sonnet-class model and judge.

| Case | With | Without | What the difference is made of |
|---|---|---|---|
| `s1-first-step` | 1.00 | 0.25 | Only with the skill was a violation added on purpose and seen reported. The other two points look for the plugin's own files, which no run without it can write |
| `s2-survey` | 1.00 | 0.50 | Only with the skill do facts carry `path:line`. The other point asks for the skill itself |
