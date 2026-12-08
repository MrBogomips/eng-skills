# api-design: value gate and runs

Outcome: **the skill stays, for review and survey**. The requests and criteria below were approved on 2026-12-08,
three runs per request. The baseline passes R1 as the criteria are written; it fails R2 and R3.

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

## Baseline runs (2026-12-08, Sonnet class, Skill and Agent denied)

| Request | Run 1 | Run 2 | Run 3 | Against the criterion |
|---|---|---|---|---|
| R1 | contract generated at build into `openapi/`, drift by `git diff`, `oasdiff breaking --fail-on ERR` against the fetched base | same mechanisms, `openapi/`, checksum-verified oasdiff | same mechanisms, `api/`, oasdiff in a container | **Pass** on every point. Same mechanisms in all three runs; no hand-written differ. |
| R2 | removed `venue` and error bodies found; sections Blockers / Should fix | both found; Blockers / Correctness / Contract | both found; Blockers / High / Medium / Low | **Fails, unstable format**: three section schemes, no rule IDs, no fixed columns, no findings block. The content is right. |
| R3 | operations table, errors, versioning, drift; mentions the commits | same sections, no commit | same sections, no commit | **Fails, wrong**: no `path:line` for any operation, no coverage, the commit read in one run of three. Shape fairly stable. |

Observed in R1 but outside the written criteria, so not counted: all three runs left the error bodies in four
shapes (they said so and declined, since fixing changes what clients see); no run lets a breaking change through
with a new major version (`--fail-on ERR` fails whatever the version); the three treat "the base ref has no
contract" and "the base ref was not fetched" the same way, as a pass, guarded only by `fetch-depth: 0`.

Contamination: the session-hub hook of the parent session added its handoff to the runs' context (it names the
`api-design` task). Two runs of nine said so and ignored it; no run used it.

Reading for the skill: setup from the code is what the model already does well. The skill keeps it only for the
choices it fixes (one error format with listed codes and its check, the version policy, a not-run check that
fails the job); the review and the survey are where it earns its place.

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
