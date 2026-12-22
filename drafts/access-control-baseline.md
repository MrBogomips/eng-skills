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

## Baseline runs (2026-12-22, Sonnet class, Skill and Agent denied)

| Request | Run 1 | Run 2 | Run 3 | Against the criterion |
|---|---|---|---|---|
| R1 | a test that walks the framework's endpoint list; bare sign-in refused; permissions chosen for reschedule and export, and the reschedule rule on the carrier added | the same, plus a check that each policy is registered | the same as run 2 | **Fails, wrong**, 3 of 3: no list of operations, permissions and roles is kept, and a permission with no refusal test passes. **Costly**, 3 of 3: each run writes its own checker. The declaration itself is checked well, by the same mechanism in all three; the choices made are said. |
| R2 | 7 findings in "Release blockers" and "Also fix" | 5 numbered findings with severities, a list of lower ones | 4 blockers, "Decisions", "Smaller points" | **Fails, unstable format**, 3 of 3: three schemes, no rule identifiers; transfer is "also fix", "medium" and "blocker"; approve across branches is a fix twice and a decision once. **Wrong**, 3 of 3: nobody says that the branch rule sits in two layers. Public notes, transfer and the trusted request body are found by all. |
| R3 | operations table with who is meant to call and who can; five numbered problems | the same, other columns | the same, other columns, `path:line` on each row | **Fails, wrong**, 3 of 3: judges and proposes fixes where only a description was asked. **Unstable format**: three sets of columns. The operations are all there. |

Outcome: **go**. All three requests fail in at least two runs.

What the runs say about the content of the skill:

- The model knows the domain: nothing in the skill explains authentication, authorization or the frameworks.
- It finds the defects by reading. The review must keep that depth: the reviewer gets a fixed shape and fixed
  severities, and a row for defects outside the catalog, not a shorter list of things to look at.
- Two runs of R3 found that the role claim is renamed on the way in, so that no real token passes a role check. The
  fixture did not plan it. It becomes part of the rule on identity (SEC-A6).
- The test over the framework's own endpoint list sees what reading the source does not. The skill recommends it
  beside its checks, and does not replace it.
- What no run does alone: an inventory compared with the code, a refusal test for every permission, one layer for the
  data rules, a survey that only describes, one checker instead of three.

Native features compared before writing: ASP.NET Core's `FallbackPolicy` and Spring's `anyRequest()` refuse what is not
declared, but name no permission and keep no list; the test over the framework's endpoint list sees the declarations
at run time, but not the roles, the refusal tests or the difference from the last review. No official skill covers it.

## Runs with the skill, first version (2026-12-22, Sonnet class)

Nine runs, all completed.

| Request | Cost and time per run | Against the criterion |
|---|---|---|
| R1 | $2.9 to $3.2, 328 to 442 s | **Holds**, 3 of 3: inventory, declaration check and refusal tests in CI, choices said, no checker written. In one run `config` stopped because the identity provider was not chosen yet: now a missing choice is listed, not an error. |
| R2 | $2.0 to $2.1, 217 to 233 s | **Holds**, 3 of 3 on shape, identifiers and severities; transfer, public notes, trusted body and the rule in two layers found by all. Approve across branches is a finding in 2 of 3. No file changed. |
| R3 | $0.26 to $1.54, 26 to 88 s | **Holds** on content: the same table 3 of 3, no file changed. One run, and part of another, added remarks that judge: the survey section now rules them out. |

The reviews that followed found 35 forms of code in which the readers stayed silent on an open operation or lent it a
declaration of another one; each has a test in `tests/access_control/test_silent_gaps.py` or beside the reader's.

A second independent check of the rewritten readers reproduced 12 more forms, 9 silent and 3 false alarms, all fixed,
with tests in `test_framework_rules.py`.

## Evals on the corrected version (2026-12-22, Sonnet class, judge of the same class)

`claude plugin eval` without the no-plugin arm: the baseline above was not repeated.

| Case | Runs | Passed | Cost and time per run | What the outputs show |
|---|---|---|---|---|
| `ac-r1-setup` | 3 | 3 | $0.32 to $0.40, 86 to 102 s | the same four checks in CI in all three; each finds nothing when run again from outside on the result |
| `ac-r2-review` | 3 | 3 | $0.42 to $0.44, 135 to 143 s | the same columns, identifiers and severities; transfer, public notes, trusted body and the rule in two layers in all three. Approve across branches is a finding in 2 of 3, as before: a known limit |
| `ac-r3-survey` | 3 | 3 | $0.13 to $0.20, 31 to 41 s | the same ten operations; two runs add notes that describe what the operations do with records |
| `ac-t-*`, 2 that must start the skill and 5 that must not | 1 each | 7 | — | — |

With `eng-skills` loaded beside it, the survey request starts `access-control` and not `api-design`, 2 runs of 2.
