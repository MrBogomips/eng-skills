# API design rule catalogue

Each rule has a stable ID and a fixed severity. A design follows them; a review cites them. An accepted ADR whose
`realizes` lists a rule adopts, specialises or waives it: then the ADR governs, and a review reports the case
under *Waived by the project* instead of as a finding. A proposed ADR waives nothing. The tailoring file chooses
a rule's variant where the *Variants* field names one; a variant is not a waiver.

Severity: **high** breaks a consumer at runtime; **medium** lets a later change break one, or leaves consumers to
guess; **low** costs clarity for those who read or generate from the contract.

Fields: *Applies to* says where the rule applies and where it does not; *Variants* names the tailoring keys
(front matter of the tailoring file) and the values that switch it (`—`: none); *Verified by* names the executable
check of [checks.md](checks.md), or `review` with the criterion the reviewer applies. A rule that realizes one of
the shared efficiency patterns for verifications cites it by ID (`EFF-1` to `EFF-6`).

## Contract and versions (`API-C`)

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| API-C1 | high | The contract is one versioned file in the repository, generated from the code, and it equals what the service exposes. | Every service with consumers outside its own process. Not internal endpoints that no consumer calls (health, metrics), when the tailoring notes them. | `contract_source`: `code` (`file` not supported yet); `contract_path`, `generate`: free | check `contract-drift` |
| API-C2 | high | A breaking change of the contract is a new version under the version policy, caught by comparison with the integration branch before the merge. | Every change to the contract file. | `version_policy`: `info-version`, `url-path`; `base_ref`: free | check `contract-compat` |
| API-C3 | medium | Consumers generate their types and mocks from the contract file at its declared path; no copy of the API types lives beside it unchecked. | Repositories and consumers that call the API from typed code. Not a consumer the project does not own. | `client_types`: `generated-from-schema`, `shared-types-package` (the types of the package are generated), `hand-written` (types only, each held to the contract by a test) | review: a client type, DTO copy or mock written by hand for an operation of the contract; with `hand-written`, only one that no test holds to the contract |
| API-C4 | low | An operation, parameter or field is marked `deprecated` in the contract for at least one release before it is removed. | Removals from a published contract. Not changes still unreleased on the branch. | `version_policy`: `info-version`, `url-path` | review: a removal in the diff whose element was not deprecated in the base contract |
| API-C5 | medium | The contract checks run on every pull request whose diff can change the contract: the sources the generator reads (the API project and what it references), the contract file, the folder of the message examples, the tailoring, the checks' script and the pipeline file; a path the selection does not know, or a diff that cannot be computed, runs them. Every push to the integration branch runs them in full. Realizes EFF-1. | Pipelines that select jobs by changed paths. Not a pipeline that runs the checks on every change. | — | review: a path filter or change detector that leaves out one of those inputs, skips the checks on an unknown path or a failed diff, or skips them on the integration branch |

## Messages (`API-M`)

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| API-M1 | high | Every message has its examples in the repository; a test makes the publisher's code produce the one it sends today, and a test makes each reader's code read all of them. | Messages sent to a broker, or files written for others. Not events inside one process. A reader the project does not own: only the publisher's side. | `messages_path`: free | check `message-contract` for a folder with no example; review: a message with no example, a test that builds the body by hand instead of calling the code that sends or reads it, two sides that disagree on a name or a type |
| API-M2 | high | A published example never changes: a new form is a new example, and the old one goes only when it is retired. | Examples on the integration branch. | `messages_retired`: file names; `base_ref`: free | check `message-contract`; review: a name in `messages_retired` while a release in use may still send that form, or a queue still hold it |
| API-M3 | medium | A reader ignores the fields it does not know, and refuses a message without one it needs. | Readers of messages. | — | review: a deserializer that fails on an unknown field, or that turns a missing one into zero or null and goes on |
| API-M4 | low | An old form still published says who removes it and by which date. | Examples that a newer form replaces. | — | review: an old example with no such line in the notes of the tailoring and no plan of `safe-migration`, or a date that is past |

## Style (`API-S`)

| ID | Severity | Rule | Applies to | Variants | Verified by |
|---|---|---|---|---|---|
| API-S1 | high | Every operation the service exposes to consumers is in the contract, with every response it can return. | Every public endpoint. Not endpoints the tailoring's notes declare internal. | — | check `contract-drift` for what the generator sees; review: an endpoint hidden from the generator (`ExcludeFromDescription`, a handler outside the routing the generator reads), or a status the code returns that the contract does not declare |
| API-S2 | medium | Errors have one format: every 4xx and 5xx body uses the error media type and schema, with a stable machine-readable code. | Every error response, including validation, not found, conflict and unhandled errors. | `error_media_type`, `error_schema`, `error_code_field`: free (default `application/problem+json`, `ProblemDetails`, `code`) | check `error-format` on the contract; review of the code: a response built outside the format (anonymous object, plain string, bare status where a body is declared), with `path:line` |
| API-S3 | medium | The error codes are listed in the contract, and a code once published is never renamed or reused. | The error schema's code field. | `error_code_field`: free | check `error-format` for the list; check `contract-compat` for a removed code; review: a code returned by the code but absent from the list |
| API-S4 | medium | A collection is paginated with the tailoring's scheme and a bounded page size, and the response says how to reach the next page. | Operations that return a list that grows with use. Not fixed lists (enumerations, settings). | `pagination`: `page`, `offset`, `cursor`, `none`; `max_page_size`: a number | review: a list operation without paging, with a different scheme, or with no upper bound on the page size |
| API-S5 | medium | A creation that clients retry accepts an idempotency key and returns the first result for a repeated key. | `POST` operations that create a resource or start a payment, when `idempotency: key`. Not with `idempotency: none`. | `idempotency`: `key`, `none` | review: a creation without the key, or a key not checked before the effect |
| API-S6 | medium | Requests and responses are types of the API, not persistence entities or domain objects exposed as they are. | Every request and response body. | — | review: an endpoint that binds or returns an ORM entity or a domain class |
| API-S7 | low | Each operation has a stable, unique operation id and a resource path in the project's naming scheme. | Every operation of the contract. | — | review: a missing or generated operation id, or a path that breaks the scheme used by the other operations |
