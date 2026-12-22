# observability: baseline and runs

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
