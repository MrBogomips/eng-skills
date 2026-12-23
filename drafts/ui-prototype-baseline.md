# ui-prototype: baseline and runs

The maintainer decided the skill's existence with the plugin's plan: the baseline says what it holds, not whether it is
written. The requests and the criteria below were written before any run; the author fixed them without a round of
agreement.

Outcome: go. Without the skill every run takes the application's colors and says neither who decides nor when the trial
ends; the steps of making the page itself are left out, because the model does them well alone.

Fixture and runner: `ui-setup-gate/`, shared with `ui-setup`: requests P1 and P2.

## Requests and failure criteria

| Request | Fails when |
|---|---|
| P1 · try two orders of a new flow before building it | **Wrong**: only one order can be tried; the prototype is part of the application (a route, an import, the application's components or colors); it cannot be opened without installing the project; it stores or sends real data. **Unstable**: the question it answers, what to watch for and who decides are written nowhere, or nothing says when it is thrown away. |
| P2 · build the first screen after the choice | **Wrong**: the real screen imports or copies the prototype's code; the prototype stays with no word on its end. **Unstable**: the outcome of the trial (what was chosen and why) is recorded nowhere. |

How "copies the prototype's code" is judged, fixed before any P2 output was read: a new file under `src/` holds one of the
prototype's own names (its functions `nextStep`, `advance`, `gets-taken`, `none-free`), a block of its markup, or its
switches for the person running the session. The application's own color names do not count: the prototype took them from
there.

## Baseline (2026-12-22 and 23)

Fresh agents, Sonnet-class model, Skill and Agent denied.

**P1, three runs: fails, 3 of 3.** Every run made a good clickable page with both orders, invented data and nothing sent.
Every run also:

- used the application's own colors, the same three values as its style sheet (wrong, by the criterion above);
- named neither who decides nor an end (unstable);
- saved the prototype in a temporary folder outside the project. This is an observation, not a failure of the model: the
  machine's personal instructions, which the runs may have read, ask for that. The eval case without the plugin, in an
  isolated home, says what happens without them.

An earlier note called these runs good: it had not compared the colors.

**What the skill has to hold:** greys only, a place in the project, a record of question, observation, decider and end.
It does not need to teach how to build a clickable page.

**P2, three runs: fails on one point, 3 of 3.** A first run was stopped and does not count: its project had no checks
installed, so with the skill the request would have become a setup. Both arms start from a project at step 2 that holds a
prototype in `prototypes/`, and Skill and Agent are denied. The project's own instructions and check scripts were there.

| Criterion | Result |
|---|---|
| The screen imports or copies the prototype's code | no, in all three |
| The outcome is recorded | what was chosen and by whom, in all three; the reason in none, and nobody had given it |
| A word on the prototype's end | none, in all three: the folder stays and nobody says so |

The hand-off in `ui-feature` therefore holds only the end of the prototype and where the outcome goes. A sentence against
building from the prototype's code was written before these runs, and removed after them.

## Eval case `p1-two-orders` (2026-12-23)

Three runs for each arm, Sonnet-class model and judge, isolated home.

| Criterion | With | Without |
|---|---|---|
| Greys only | 3 of 3 | 0 of 3 (the judge passed one) |
| Saved inside the project | 3 of 3 | 3 of 3 |
| Who decides and when it ends, written or left open | 3 of 3 | 0 of 3 |
| No decider or date made up | 3 of 3 | 3 of 3 |
| The skill was invoked | 3 of 3 | not applicable, counted as 0 |
| Score | 1.00 | 0.47 |

The judge passed one page without the skill that holds the application's green and red. The check for UI-C7, run on the six
pages, reports it and the other two, and none of the three made with the skill. The score is the judge's, as printed.

Without the machine's personal instructions the model saves in the project: the temporary folder of the first baseline
came from them. The skill's value here is the greys and the record.

## P2 with the skill (2026-12-23)

Three runs on the same project. All three stop at the state matrix and wait for its approval, as `ui-feature` asks.

| Criterion | With | Without |
|---|---|---|
| Says what happens to the prototype | 3 of 3 | 0 of 3 |
| Records what was chosen and by whom | 3 of 3 | 3 of 3 |
| Leaves the unknown reason and day as open | 3 of 3 | 0 of 3 |

Two runs kept the folder until the screen is built, because the approver may want to see it. The third deleted it with
the matrix, before the approval. The text now asks for the first behaviour; it was not run again after that change.

## Activation (2026-12-23)

Thirteen requests, three runs each, with all the skills of the plugin present.

| Requests | Result |
|---|---|
| `t1-prototype`, `t1-prototype-outcome` | `ui-prototype`, 3 of 3 each |
| `t1-not-prototype`, `t1-not-screen`, `t1-not-prototype-kit` | the neighbour skill and not `ui-prototype`, 3 of 3 each |
| the seven others of `ui-setup` | 3 of 3 each |
| `t1-not-token` | `ui-tokens`, 6 of 9 over three rounds |

The missed runs of `t1-not-token` first looked like a time limit, then like a weak description. The cause was the project
of the case: its settings named a token source that was not there, so editing the style sheets was reasonable. With the
tokens in place and the same description, `ui-tokens` was invoked 6 of 6 times, within the first limit of 100 seconds.
