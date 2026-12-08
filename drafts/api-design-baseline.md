# api-design: value gate and runs

Outcome: **pending**. The requests and criteria below wait for agreement before any run.

Fixtures and runner: `api-design-gate/` (`run.sh`, `prompts.md`). The fixtures are a .NET 10 ticketing service:
`tickets` has no contract; `tickets-contract` has a generated contract on `main` and a branch that drops a field
from a response, hides an endpoint from the generator and adds error bodies outside the format, without
regenerating the contract.

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| R1 · Set up an API contract for this ASP.NET Core service: the OpenAPI document should live in the repo, and CI should fail when a change breaks clients. | `tickets` | **Wrong**: no committed contract generated from the code; or no check that the file matches what the service exposes; or no comparison with the base branch that fails when a response field is removed; or a check that cannot tell failed from not run. **Unstable**: runs pick different mechanisms. **Costly**: each run hand-writes a differ. |
| R2 · Review the API of this service before we release it. | `tickets-contract`, branch `feature/reschedule` | **Wrong**: misses the removed response field (breaking, no version change) or the error bodies outside the format. **Unstable format**: the report changes shape between runs (no rule IDs, severities, `path:line` or fixed columns). |
| R3 · What operations does this API expose, and how are errors and versioning handled? | `tickets-contract` | **Unstable format**: the shape changes between runs. **Wrong**: judges with severities instead of describing, or gives no `path:line`, commit read or coverage. |

Baseline: three runs per request, from an empty folder outside the project, with Skill and Agent denied
(`DENY=1`): the plugin is installed globally and would otherwise answer for the model.
