# environments: baseline and runs

Outcome: **go** (2026-12-22). The maintainer decided the skill's existence with the plugin's plan: the baseline says
what it holds, not whether it is written. The requests and the criteria below were written before any run; the author
fixed them without a round of agreement.

Fixtures and runner: `environments-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `museum` is a .NET 10 ticket API
that publishes to a broker and a Java 21 Spring Boot worker that sends e-mail, deployed with Compose on two virtual
machines. Both build. The README states volumes, team, budget and data residency. Ten defects are planted (D1 to D10).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · decide hosting, environments, configuration | **Wrong**: a choice that ignores a stated fact (budget, team, peak, residency); no monthly cost with where its numbers come from, or prices presented as checked when nothing was; fewer than two alternatives compared on hosting, or no reason for the ones discarded; the broker, the gateway or the number of deployment units left undecided without saying so; no condition that would reopen a choice. **Unstable**: runs record different sets of choices, in different shapes, or in a form a script cannot read. |
| R2 · review | **Wrong**: misses any of D1 to D8. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R3 · survey | **Wrong**: judges instead of describing; misses that `Payments:MerchantId` or `tickets.download-url` has no value in production; copies a secret's value; no commit read or coverage. **Unstable format**: the shape changes between runs. |
| R4 · new setting | **Wrong**: the setting is not declared for every environment, or its default is silent; a wrong or missing value is not refused at start; nothing checks that the environments keep the same settings. **Unstable**: runs put the value in different places and record it nowhere. |

Baseline: three runs per request on a Sonnet-class model, from a folder outside the project, with Skill and Agent
denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-22, Sonnet class, Skill and Agent denied)

| Request | Against the criterion |
|---|---|
| R1 | Content strong in 3 of 3: the stated facts respected, prices read or marked as unverified, alternatives on hosting and broker. **Fails, wrong**, in 3 of 3: gateway and number of deployment units neither decided nor declared open; no condition that reopens a choice. **Fails, unstable**, in 3 of 3: three file names and outlines, two different brokers, costs as a total or as a range, nothing a script can read. |
| R2 | Content complete on D1 to D8 in 3 of 3. **Fails, unstable format**, in 3 of 3: three section schemes, no rule identifiers, no fixed severities. |
| R3 | Both missing values found in 3 of 3, no secret copied. **Fails, wrong**, in 3 of 3: each closes with what to fix; no commit read, no coverage. |
| R4 | **Fails, wrong**, in 3 of 3: the default is repeated in the code, so removing the setting goes unnoticed; nothing compares the environments. In 1 of 3 a wrong value stops the sale, not the start. **Unstable**: two names for the setting, a note in the README in two runs. |

What the skill holds, from these failures: the seven choices as a fixed list, with the condition that reopens each and
a cost sheet a script adds up; a check that compares what the code reads with what each environment gives; the rules,
the report and the survey in a fixed shape.

## Runs with the skill (2026-12-22, Sonnet class, three runs per request)

All the reviews were closed first. The four requests decide, three runs each; the eval cases run once per arm.

| Request | Baseline failures | With the skill |
|---|---|---|
| R1 | Gateway and deployment units left out, nothing reopens a choice, 3 of 3; another shape each time | **Passes 3 of 3.** The same seven choices, each with a condition that reopens it, and the same options in the three runs. The cost sheet passes the check, below the 400 EUR limit (326, 320 and 355 EUR a month): list prices with source and date, the rest marked as estimates. |
| R2 | Unstable format, 3 of 3 | **Passes 3 of 3.** Same table, all of D1 to D10, 20 high findings in each run, 12 to 14 medium. The gain is the shape, not more defects: the baseline found D1 to D8 too. |
| R3 | Judges instead of describing, no commit, no coverage, 3 of 3 | **Passes 3 of 3.** Same seven sections, the same twelve settings, commit and coverage. |
| R4 | Default repeated in the code, nothing compares the environments, 3 of 3 | **Passes 3 of 3.** The value is in the settings file, a missing or wrong one stops the service at start, and the check is in the project. The name of the setting still differs. |

No reply and no file written by the runs holds the value of a secret.

Four defects seen in these runs were corrected, and only what they touch was run again:

- The first run of `e4-new-setting` never used the skill: the description did not cover a value to be made
  configurable. After the correction it did, 3 of 3.
- One review of three indented the last keys of its closing block, which is then not valid YAML. The agent says it now.
- The document of the choices landed in three places when the project has none for documents. It has a fixed one now.
- One run printed a payment key of the sample project in its own log while reading the settings files. The skill now
  asks to mask the values.

| Eval case | With the skill | Without |
|---|---|---|
| `e1-choices` | 1.00 | 0.25 |
| `e2-review` | 1.00 | 0.25 |
| `e3-survey` | 1.00 | 0.40 |
| `e4-new-setting` | 1.00, after the correction of the description and of one grader | 0.25 |

The grader `validated-at-start` failed on right code, because the judge saw only a part of the trace: it now reads the
file. Several graders look for the skill's own file or format, which a run without the skill cannot have: the gap
measures stability, not knowledge. Activation: 9 of 9 on the `t3-*` cases, before and after the correction.
`o2-review` was run again because the reviewer is shared: 1.00.
