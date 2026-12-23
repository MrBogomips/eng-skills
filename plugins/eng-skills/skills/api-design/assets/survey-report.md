# API survey: {repository or path}

{YYYY-MM-DD} · Commit: {short hash} · Scope: {paths} · Decisions read: {ADR IDs, or none} · Tailoring: {path, or none}

{Describe; never judge. No findings, no severities, no advice in this report; the one proposal is Proposed
tailoring.}

## Contract

| Item | Value | Reference |
|---|---|---|
| Style | {REST} | {src/Api/Program.cs:3} |
| Contract source | {generated from code at build / written by hand / none} | {src/Api/Api.csproj:9} |
| Contract file | {contract/openapi.json, OpenAPI 3.1.1, or none} | {path} |
| Contract version | {info.version, or none} | {contract/openapi.json:5} |
| Versioning | {info.version / URL prefix /v1 / header / none seen} | {path:line} |
| Error format | {problem details / own schema / mixed: each form with a count} | {path:line} |
| Error codes | {list in the contract / codes in code only / none} | {path:line} |
| Pagination | {page / offset / cursor / none; parameter names} | {path:line} |
| Idempotency | {Idempotency-Key header / none seen} | {path:line} |
| Contract checks | {drift, compatibility, error format, messages in CI, or none} | {.github/workflows/ci.yml:20} |
| Consumers' types | {generated from the contract at path / hand-written / not in this repository} | {path:line} |

## Operations

{One row per operation the code exposes, contract or not. In contract: yes, no, or differs (and how).}

| Method | Path | Operation id | Handler | In contract | Success | Errors (status, format) | Deprecated |
|---|---|---|---|---|---|---|---|
| {GET} | {/v1/stations/{id}} | {GetStation} | {src/Api/Stations.cs:22} | {yes} | {200} | {404 problem+json} | {—} |

## Messages

{One row per message the code sends to a broker or writes for others. "none found" when there is none.}

| Message | Sent at | Fields as sent | Read at | Fields as read | Example |
|---|---|---|---|---|---|
| {loan.due} | {path:line} | {loanId, days} | {path:line, or not in this repository} | {loanId, days} | {path, or none} |

## Error responses in the code

{Each distinct way the code builds an error body, with a count and every place, as facts.}

- {problem details via Results.Problem}: {n}; {path:line, ...}

## Not present

{What the API does not have in the scope, one per line: a contract file, a version, an error code list,
pagination, idempotency keys, contract checks.}

## Proposed tailoring

{The front matter keys the rows above support, as a diff to `.eng-skills/api-design.md`. Applied only on the
user's yes.}

## Coverage

- Read in full: {count, and the folders}
- Sampled: {folders read in part, and how they were chosen, or none}
- Not read: {path, reason} {one per line, or none}
