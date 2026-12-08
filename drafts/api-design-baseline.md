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

## Trial on the layered CRUD reference project (contract from the code)

2026-12-08 · Sonnet class · with the skill (`--plugin-dir`), on a local clone of the reference project at its
bootstrap commit plus seven instrument and maintenance endpoints added for the trial (the project had only a
health endpoint). Request: R1, with "where something is missing, choose and say so".

- The skill ran end to end: tailoring created, build-time generation into `contract/openapi.json`, every error
  body moved to one `ApiError` with listed codes, pagination capped at 100, the script copied to
  `.eng-skills/api-design/`, a `contract` CI job with the three checks and a pinned `oasdiff`, pattern
  references in `docs/patterns/`, an `AGENTS.md` section.
- Two builds wrote identical bytes. Drift and error-format passed; compat, tried with an operation removed, failed
  with "API removed without deprecation", then passed once reverted.
- It listed the behaviour changes the setup makes for existing clients (error bodies, a 404 that was an empty
  list, paging of a list) and the decisions worth an ADR.
- Fixed in the skill after the trial: an incremental build did not rewrite a deleted contract, so the template's
  `generate` command now uses `--no-incremental`.
- Not done in the trial: the `api-reviewer` review, and the CI job on a real pull request.

## Runs with the skill

| Run | Model | Result against the criterion |
|---|---|---|
| R2 | Sonnet class | Pass. Fixed report shape, 16 findings with rule IDs and `path:line`; all three checks run (drift, compat and error-format failed, each reported); removed `venue` reported as API-C2 with no version change (three operations); the hidden attendee endpoint, every off-format error body (seven places) and the undeclared statuses reported; decisions needed listed; closing findings block present. |
