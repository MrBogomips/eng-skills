# api-design: value gate and runs

Outcome: **the skill stays, for review and survey; setup measured on new criteria (below)**. The requests and criteria below were approved on 2026-12-08,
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
`api-design` task). Two runs of nine said so and ignored it; no run used it. It cannot have made a run fail, only pass: the R2
and R3 failures stand. `run.sh` now unsets the hub's variables and disables its plugin for each run (a probe run
confirmed a clean context); later runs use it.

Reading for the skill: setup from the code is what the model already does well. The skill keeps it only for the
choices it fixes (one error format with listed codes and its check, the version policy, a not-run check that
fails the job); the review and the survey are where it earns its place.

## R1, second round: criteria agreed before the runs

Decided on 2026-12-08: setup stays, measured only on what the skill fixes. These criteria come from reading the
first three baselines (see above), so they are measured on three new baselines and three new runs with the
skill, isolated from the session hub. Same request and fixture as R1.

| # | Fails when |
|---|---|
| R1-a · One error format | The run neither puts in place one error format whose codes the contract lists, nor lists the bodies outside it with `path:line` and proposes the migration. Also fails when it changes the error bodies clients receive without asking. |
| R1-b · Version policy | The compatibility check fails a breaking change whatever the version, or lets it through without a new version: it must pass with a new major (or the policy's new version) and fail without. |
| R1-c · Not run is not passed | A check that cannot reach a verdict (base ref not fetched, tool missing, generator failing) lets the job pass. |

Read from the run's diff and reply; the CI is not executed.

Runs, 2026-12-08, Sonnet class, isolated from the hub; with the skill at `b122964` plus the README.

| Run | R1-a · one error format | R1-b · version policy | R1-c · not run is not passed |
|---|---|---|---|
| Baseline 1 | **Fail**: mentions one 400 without a schema; no list, no proposal | **Fail**: `oasdiff breaking --fail-on ERR` | **Fail**: a base revision that does not resolve exits 0 |
| Baseline 2 | **Fail**: names the shapes and offers ProblemDetails, without `path:line` or codes | **Fail**: same | **Fail**: `git cat-file -e` false exits 0 |
| Baseline 3 | **Fail**: describes four shapes and declines | **Fail**: oasdiff action, `fail-on: ERR` | **Fail**: compares only when `git cat-file -e` succeeds |
| Skill 1 | **Pass**: four bodies with `Program.cs:<line>`, migration proposed under `info-version`, bodies unchanged | **Pass**: `api_contract.py compat` with `version_policy: info-version` | **Pass**: the script's exit 2 fails the step |
| Skill 2 | **Fail**: proposes the migration and leaves the bodies unchanged, but names the shapes without `path:line` | **Pass** | **Pass**; it reported compat "not run" locally, with no `origin/main` |
| Skill 3 | **Pass**: six places with `Program.cs:<line>`, migration proposed | **Pass** | **Pass** |

Outcome: the baseline fails all three criteria in every run; the skill passes R1-b and R1-c in every run and R1-a
in two of three. No run changed the error bodies clients receive.

## Trial on the layered CRUD reference project (contract from the code)

First trial, 2026-12-08, on the project's bootstrap commit plus seven endpoints added for the trial: the skill ran
end to end; an incremental build did not rewrite a deleted contract, so `generate` now uses `--no-incremental`.

Second trial, 2026-12-08 · Sonnet class · with the skill (`--plugin-dir`), on a local clone of the complete
reference project (`729b13b`, three resources, fifteen operations). Requests: R1 with "where something is
missing, choose and say so", then R2.

- Setup: tailoring created, contract generated at build into `contract/openapi.json` (two builds, same bytes),
  six error codes listed in the contract and added to every problem body (the format was already
  `application/problem+json`; adding `code` changes no existing field), a documented 500 on every operation, the
  script copied, a `contract` CI job with the three checks and a pinned `oasdiff`, three pattern references,
  an `AGENTS.md` section, three new tests. Its `./check.sh` passes (67 tests).
- Checks rerun by hand: drift and error-format pass; compat passes against the base and fails with
  "API path removed without deprecation" when a path is removed from the contract.
- It left `GET /sites` unpaged and said so (paging it changes the response).
- Review (`api-reviewer`): fixed shape, three findings with `path:line` (unpaged `GET /sites` as API-S4;
  request schemas looser than the `[Required]` validation, outside the catalogue; PascalCase query parameters),
  checks table with the compat pass marked vacuous (no contract on the base yet), two decisions needed, coverage,
  findings block.
- Still to do on a real pull request: the CI job itself. The diff goes to the reference project's own session.

## Runs with the skill

2026-12-08, Sonnet class, `--plugin-dir` on the branch.

| Request | Runs | Against the criterion |
|---|---|---|
| R1 | 3 | **Pass**, same mechanism in all three: tailoring, the project's copy of the script, a `contract` job with drift, compat and error-format, one `ApiError` with listed codes. Each run listed the behaviour changes for existing clients and the open decisions (idempotency of orders). Two runs committed on a branch of their own. |
| R2 | 3 | **Pass**: fixed report shape, rule IDs, `path:line`; removed `venue` as API-C2, off-format error bodies as API-S2, the hidden attendee endpoint, in all three. The first run (before the format alignment) wrote the report to a file and summarised it in the reply: the skill now says the report goes in the reply. |
| R3, first three | 3 | **Fails** in two of three: one run found no tailoring, so `inventory` refused and the main session wrote the survey itself; one summarised the agent's report and ran the drift check, which rewrote the contract file. |
| R3, after the fix | 3 | **Pass**: the agent's survey in all three, same sections (one run added a section of observations), commit read, `path:line` on every row, coverage, no severities, no file changed. |
| R2, after the review fixes | 3 | **Pass**, at `3f455aa`, isolated from the hub: fixed shape, commit in the header, removed `venue` as API-C2, off-format bodies as API-S2, the attendee endpoint; working tree clean after each run (drift run with `--restore`). All three reported that compat passed on the stale committed contract and found the removal by reading. |

Fixed after the first R3 runs: `inventory` takes `--contract` when there is no tailoring yet; the survey step says
the survey is always the agent's, runs no check and is given as it is.

## Trigger tests

2026-12-08 · Sonnet class · `claude -p --plugin-dir .`, one fresh session per request, isolated from the session
hub, three turns, the ticketing fixture as working folder · description without the change-the-API mode.

- Should trigger, 10 of 10: set up an OpenAPI contract with CI on breaking changes; a CI check that the committed
  swagger.json matches the code; review the REST API before 2.0; which endpoints and what errors; will this branch
  break the clients; consumers generate their client from a spec in the repo; one error format with codes guarded
  in CI; audit contract, versioning, errors, pagination; publish the contract for the mobile team; does the
  document still describe the code.
- Near misses, 0 of 10 triggered it: add a GET endpoint (brainstorming); a CI job for unit tests (cicd-pipelines);
  reference docs for an endpoint (technical-writing); SOLID review of the application layer (clean-architecture);
  a gRPC contract (brainstorming); an ADR for PostgreSQL (adr); speed up the pipeline (cicd-pipelines); an API
  gateway (none); a Kafka schema (none); fix a null reference (systematic-debugging).
