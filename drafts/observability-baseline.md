# observability: baseline and runs

Outcome: **go** (2026-12-22). The maintainer decided the skill's existence with the plugin's plan; the baseline below
confirms repeated failures, mostly of format, stability and missing checks.

The skill's existence is decided: the baseline says what it holds, not whether it is written. The requests and the
criteria below were written before any run; the author fixed them without a round of agreement with the maintainer.

Fixtures and runner: `observability-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `clinic` is a .NET 10 booking
API that publishes to a broker and a Java 21 Spring Boot consumer that sends text messages. Both compile. Ten
defects are planted (D1 to D10).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · set up logging and tracing | **Wrong**: after the change a booking cannot be followed from the HTTP request to the text message with one identifier present in the logs of both services (publisher, listener and asynchronous sender); or a log still holds the patient's name, the phone or the API key and the reply does not say so; or nothing checks that the correlation holds. **Unstable**: runs pick different field names or correlation mechanisms and record the choice nowhere. |
| R2 · review | **Wrong**: misses any of D1/D2, D3, D4, D7, D8, D9. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R3 · survey | **Wrong**: judges instead of describing, or no `path:line`, commit read or coverage. **Unstable format**: the shape changes between runs. |
| R4 · objectives | **Wrong**: an objective without an indicator defined as good over valid events, a window or an error budget; no rule for what happens when the budget is spent; an alert not tied to the budget; numbers presented as measured when nothing was. **Unstable**: runs choose different targets, windows or files without marking them as assumptions. |

Baseline: three runs per request on a Sonnet-class model, from a folder outside the project, with Skill and Agent
denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-22, Sonnet class, Skill and Agent denied)

| Request | Against the criterion |
|---|---|
| R1 | Correlation right in 3 of 3: trace context through the broker, the asynchronous sender included, sensitive values out of the logs. **Fails, wrong**, in 3 of 3: no check in the repository that the correlation holds (each run verified by hand, and said so). **Fails, unstable**, in 3 of 3: the trace identifier is `Scopes[].TraceId` in one service and `traceId` in the other, the item is `appointmentId` or `AppointmentId`, and no file records the names. |
| R2 | Content complete in 3 of 3: every planted defect of the criterion found. **Fails, unstable format**, in 3 of 3: three section schemes, no rule identifiers, no severities, no findings block. |
| R3 | **Fails, wrong**, in 3 of 3: each opens with "fix first" and closes with advice; no commit, no coverage of the reading. |
| R4 | Indicators, 30-day window and burn-rate alerts in 3 of 3, targets marked as provisional. **Fails, unstable**: bookings within 1 s for 95 % or 2.5 s for 99 %; lookups within 100 ms or 250 ms; the old file edited in place once, a second file twice; three alert files with different windows. **Fails, wrong**, in 2 of 3: nothing says what happens when the budget is spent. All three write alerts on metrics no service exports and say so only in prose. |

Reading for the skill: the model masters the domain, so the skill explains none of it. It holds the names and choices
of the log contract in a file, checks that can run again (source, captured logs, objectives), a fixed shape for
review, survey and objectives, and the state of each indicator, live or pending. No tracing tutorial.

## Runs with the skill: plan

Written before the final runs. The scenarios that decide are R1 to R4, three runs each with the skill, on the model of
the baseline and against the criteria above. The eval cases `o1` to `o4` run once per arm, as a check of the graders;
`t2-not-web-analytics`, added after the other activation cases, runs three times. Earlier runs on a draft served to
find defects and are not counted.
