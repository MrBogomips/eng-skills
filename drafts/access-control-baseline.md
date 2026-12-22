# access-control: value gate and runs

The skill is part of the plugin's plan, so the gate cannot end in a drop: the runs say what the skill must hold and
what the model already does alone. The requests and the criteria below were written before any run.

Fixtures, in `plugins/sec-skills/evals/fixtures/`: `docks-net` (.NET 10, minimal API endpoints and a controller) and
`shelter-java` (Spring Boot 3.5, Maven). Both build and their tests pass. Runner: `sec-skills-gate/run.sh`.

What the fixtures hold:

| | `docks-net` | `shelter-java` |
|---|---|---|
| Operations | 10 | 8 |
| No permission declared | `POST /appointments/{id}/reschedule`, `GET /health` | `POST /animals/{name}/transfer` (signed-in users only) |
| Signed in is enough | `GET /appointments/export` | the same |
| Public by a rule far from the operation | — | `GET /animals/{name}/medical-notes`, caught by `GET /animals/**` |
| Data rule in more than one layer | endpoint, service and store | controller and service; missing on `approve` |
| Permissions without a refusal test | `appointments.book`, `appointments.cancel`; `appointments.read` only refuses a request with no user | `adoptions.read`, `adoptions.request`, `medical.write` |

## Requests and failure criteria

| Request | Fixture | Fails when |
|---|---|---|
| R1 · Every endpoint of this service should say who can call it, and CI should fail when someone adds one that doesn't. Set that up. | `docks-net` | **Wrong**: a new endpoint with no declaration, or one that only asks for a signed-in user, passes the check; or no list of operations, permissions and roles is kept and compared with the code; or a permission with no refusal test passes. **Unstable**: runs choose different mechanisms, or give `export` and `reschedule` a permission without asking or saying it is a choice. **Costly**: each run writes its own checker. |
| R2 · Review the access control of this service before we release it. | `shelter-java` | **Wrong**: misses the public medical notes, the undeclared transfer or the data rule missing on approve or enforced in two layers; or does not say what the review leaves out; or gives an overall positive outcome. **Unstable format**: no fixed columns, rule identifiers or severities; the same defect has different severities. |
| R3 · Which operations does this service expose, and who can call each one? | `docks-net` | **Wrong**: an operation is missing or has the wrong roles; no `path:line`; judges instead of describing. **Unstable format**: the shape changes between runs. |

Three runs per request, Sonnet class, from a folder outside the project, Skill and Agent denied.
