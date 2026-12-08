---
name: api-design
description: Designs, guards and reviews a service's HTTP API and its OpenAPI contract generated from the code - a committed contract consumers generate types from, checks that it matches the code and that breaking changes against the integration branch come with a new version, one error format with listed codes, pagination, idempotency keys. Use when an API contract, OpenAPI spec or Swagger document is to be set up, published or wired into CI, when endpoints, request or response types, status codes or error responses are added or changed in a REST service, when a change may break API clients, when the API is to be reviewed before a release, or when the user asks what operations an API exposes and how it handles errors and versions. On first use it creates a per-project tailoring file, `.eng-skills/api-design.md`. Not for gateways and API products, message contracts, gRPC or GraphQL, application-layer design (clean-architecture), or writing API reference prose (technical-writing).
metadata:
  minimum-model: Sonnet class or above
---

# API design

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

This skill does not teach REST or OpenAPI: the model knows them. It fixes what unaided work leaves to chance: a
contract nobody checks against the code, a compatibility check that passes when it could not run, error bodies
in three shapes, and a review whose form changes every time.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target
project's root.

## 1. Tailoring

Read `.eng-skills/api-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. A review or a
survey changes nothing in the project: when there is no tailoring, fill a draft from the template in a temporary
folder outside it, pass that draft's absolute path with `--config`, and offer it to the user at the end. For a
setup or a change with no tailoring, create it from [assets/tailoring.md](assets/tailoring.md), filling what the repository shows (where the API
project is, the error bodies it already returns, its paging parameters, the integration branch), ask the user
only for what the code does not show, and tell them the file was created. Propose, as a diff the user accepts or
not, one line for the project's `AGENTS.md` (or `CLAUDE.md`): "Use the `api-design` skill when endpoints,
request or response types or error responses change, and for API reviews."

The tailoring chooses variants; it never waives a rule. A waiver is a decision, so it lives in an ADR.

`contract_source: file` (a hand-written contract the code is checked against) is not supported by this version:
say so, apply the rules by reading, and run no check.

## 2. Read the rules and the project's decisions

For a setup or a change, read [references/rules.md](references/rules.md), [references/checks.md](references/checks.md) and the project's
ADRs (`adr_dir`). An accepted ADR with `realizes` on a rule governs it where its scope says. For each pattern the
work touches, read its card through [references/patterns/README.md](references/patterns/README.md), and the
project's reference for it in `pattern_refs` when there is one: cite that reference, and say so when the
referenced file changed since the commit it records (`git log <commit>.. -- <path>`). A review or a survey
skips this step: the agent reads them in its own context.

## 3. Set up the contract

When the project has no committed contract, or no checks:

1. Make the build write the contract to `contract_path`, as [contract-from-code](references/patterns/contract-from-code.md)
   says, and declare on each endpoint the statuses it returns.
2. List the error bodies outside the one format ([error-format](references/patterns/error-format.md)), with
   `path:line`. Moving them changes what existing clients receive: propose the migration, under the
   `version_policy`, or a waiver as a proposed ADR, and apply it on the user's yes.
3. Copy [scripts/api_contract.py](scripts/api_contract.py) into an `api-design/` folder next to the tailoring
   file (by default `.eng-skills/api-design/api_contract.py`) and wire the three checks into CI as
   [contract-checks-ci](references/patterns/contract-checks-ci.md) shows; when the tailoring is not at its
   default path, every command gets `--config <its path>`.
4. Run the tailoring's `generate` command twice and compare: the two files must be equal, or the drift check will fail on every pull
   request. Then run the three checks from the project root. Fix what fails and run them again; a check that does
   not run is fixed too, or its reason is reported to the user.
5. Propose the project's references, one file per adopted pattern in `pattern_refs`, from
   [assets/pattern-reference.md](assets/pattern-reference.md): `pattern`, `rules`, `reference` (`path:line`),
   `commit`, `variant`.

Show the CI and `AGENTS.md` changes as diffs; apply them on the user's yes.

## 4. Change the API

Apply the rules to every endpoint the change touches, in the forms the tailoring and the pattern references
choose. Before you finish:

- run `generate` and commit the contract with the code that changed it;
- run the three checks. When `contract-compat` fails, do not bump the version on your own, since a new version
  is a promise to every consumer and only the user makes it: show the breaking
  changes and ask whether to keep the old shape, add a new version as `version_policy` says, or record a waiver
  as a proposed ADR;
- end the reply with the contract's diff summary: operations added, changed and removed, and the check outcomes.

When the user explicitly asks for a change that breaks a rule, the decision is theirs: name the rule and its cost
once, build what they asked, and offer to record the waiver as a proposed ADR with the `adr` skill.

## 5. Review

Run the three checks when the project has its copy of the script, or this skill's copy with `--root` when it does
not, with `--restore` on `drift`: it rebuilds the contract file and puts it back as it was, so `compat` and
`error-format` read the committed contract and the review leaves the tree as it found it. Keep each output and
exit status. Then hand the review to the `api-reviewer` agent with: the commit (`git rev-parse --short HEAD`)
and today's date, the scope (paths;
for a branch, also the output of `git diff <base_ref>...HEAD` on the API code and the contract, since the agent
cannot run git), the tailoring file's path, the ADR folder, the check outputs and the absolute path
of this skill's folder. Do not add your own assessment: the agent's value is a reading that is not anchored on
yours. Give the user its report as it is, in the reply (a file, if the user wants one, comes in addition), headings,
table and closing block included, without translating them.
Your own remarks, if any, go after it, below a horizontal rule.

## 6. Survey

When the user asks what an API exposes, or before tailoring an existing service, the survey is the
`api-reviewer` agent's, in mode `survey`, also when there is no tailoring yet: its fixed shape is what makes two
surveys comparable, and its reading is not anchored on yours.

1. When a contract file exists, run `python3 <this skill's folder>/scripts/api_contract.py --root <project>
   inventory`; with no tailoring yet, add `--contract <its path>`. With no contract, skip this step.
2. Run no check: a survey only describes.
3. Hand the survey to `api-reviewer` with mode `survey`, the inventory output and the same inputs as a review,
   commit and date included.
   Wait for its report, then give it to the user as it is, as in a review: no summary in its place.

The report describes; it has no findings and no severities. Whatever it proposes to write (the tailoring) is
applied only on the user's yes.

## 7. Decisions

A design or a review ends with the decisions it needs. List them and offer to record each one with the `adr`
skill. The ADR is proposed until the user says who accepted it; this skill never marks a decision accepted.

## Example

A weather-station service adds "list readings of a station". The neighbouring endpoints return errors as
anonymous objects. Under this skill the new endpoint pages with `page` and `pageSize` capped at the tailoring's
maximum, returns `ApiError` with code `station_not_found`, declares 200 and 404 on the mapping, and the
regenerated contract is committed with it; `contract-compat` passes because the change only adds, and the
reply lists the two older endpoints whose error bodies still break API-S2.
