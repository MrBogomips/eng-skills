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
