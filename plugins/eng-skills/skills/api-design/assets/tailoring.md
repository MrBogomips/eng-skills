---
# API style. This version of the skill supports rest (OpenAPI).
style: rest
# Where the contract comes from: code (generated from the code at build time, committed) or file (written
# by hand, the code checked against it; not supported by this version of the skill).
contract_source: code
# The versioned contract file (JSON), relative to the project root. Consumers generate types and mocks from it.
contract_path: contract/openapi.json
# One command, from the project root, that rewrites contract_path from the code.
generate: 'dotnet build src/{Api} --configuration Release --no-incremental'
# Integration branch the contract is compared with (in CI, fetch it first).
base_ref: origin/main
# info-version: a breaking change needs a new major in info.version. url-path: a breaking change needs a new
# /v{n} prefix; only removing operations of an older prefix is allowed.
version_policy: info-version
# The one error format: media type of every 4xx/5xx body, its schema in the contract, and the field that
# carries the stable error code (its enum is the list of codes).
error_media_type: application/problem+json
error_schema: ProblemDetails
error_code_field: code
# Where a frontend's types come from: generated-from-schema, shared-types-package or hand-written. Without
# a frontend, take the key away.
client_types: generated-from-schema
# Messages sent to a broker: the folder of their examples, one JSON file for each form of each message, and the examples
# no longer in use, on one line. Without messages, take both keys away.
messages_path: contract/messages
messages_retired: []
# Pagination of collections: page (page, pageSize), offset (offset, limit), cursor (cursor, limit), none.
pagination: page
max_page_size: 100
# Idempotency of retried creations: key (an Idempotency-Key header) or none.
idempotency: none
# Folder of the code references of the patterns the project adopted, one file per pattern.
pattern_refs: docs/patterns
# Where the project's ADRs live; decisions go to the adr skill.
adr_dir: docs/adr
# Language of the documents this skill writes.
language: en
---

# Tailoring: api-design

How this project designs and guards its API contract. Read by the `api-design` skill, the `api-reviewer` agent
and the project's copy of `api_contract.py` (the keys of the front matter above). Written by the `api-design`
skill: edit the values, keep the keys. Nothing below the front matter is read by a script.

## Notes

Prose for people: who consumes the contract, which clients are external, anything the values above do not
say. Waivers belong in ADRs, not here.
