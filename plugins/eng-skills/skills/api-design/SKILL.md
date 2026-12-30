---
name: api-design
description: "Sets up, guards and reviews a service's HTTP API, its OpenAPI contract, generated from the code, and the contracts of its messages. Use when an API contract, OpenAPI spec or message format is to be set up or checked in CI, when an API is to be reviewed before a release, when a change may break clients or readers of a queue, or when asked what an API exposes. Adds a tailoring file, `.eng-skills/api-design.md`. Not for how services exchange data (integration-design), single endpoints, gateways, gRPC, GraphQL, application layers (clean-architecture), or reference prose (technical-writing)."
metadata:
  minimum-model: Sonnet class or above
---

# API design

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

This skill does not teach REST or OpenAPI: the model knows them. It fixes what unaided work leaves to chance: a
contract nobody checks against the code, a compatibility check that passes when it could not run, error bodies
in three shapes, a message whose new form breaks the ones already in the queue, and a review whose form changes every
time.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the target
project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill api-design`. If it prints a time,
call the same script before the final reply, for whatever reason: `end --skill api-design --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error
stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record. The mode is `setup`,
`review` or `survey`.

## 1. Tailoring

Read `.eng-skills/api-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. A file in the earlier form, with the values in a
fenced `api-config` block, is rewritten by `python3 "${CLAUDE_SKILL_DIR}/scripts/api_contract.py" --config <path>
migrate`, which keeps every key, value and comment; tell the user. In a setup, migrate the file itself and copy
the script over the project's copy (section 3, step 3), which reads only the form it was written for; in a review
or a survey, migrate a copy in a temporary folder, pass it with `--config`, and offer the migration at the end.

A review or a survey changes nothing in the project: when there is no tailoring, fill a draft from the template in a
temporary folder outside it, pass that draft's absolute path with `--config`, and offer it to the user at the end. For a
setup with no tailoring, create it from [assets/tailoring.md](assets/tailoring.md), filling what the repository shows
(where the API project is, the error bodies it already returns, its paging parameters, the integration branch), ask the
user only for what the code does not show, and tell them the file was created. The file is committed with the
project. Propose, as a diff the user accepts or not, one line for the project's `AGENTS.md` (or `CLAUDE.md`):
"Use the `api-design` skill when the API contract or its checks change, and for API reviews."

The tailoring chooses variants; it never waives a rule. A waiver is a decision, so it lives in an ADR.

The checks are sized to the change (API-C5, EFF-1): a pull request runs them when its diff can change the contract, and
the integration branch runs them on every push, so a selection that misses a path is caught there. The checks are
scripts, not model work (EFF-4).

`contract_source: file` (a hand-written contract the code is checked against) is not supported by this version:
say so, apply the rules by reading, and run none of the three checks of the HTTP contract.

## 2. Read the rules and the project's decisions

For a setup, read [references/rules.md](references/rules.md), [references/checks.md](references/checks.md) and the
project's ADRs (`adr_dir`). An accepted ADR with `realizes` on a rule governs it where its scope says. For each pattern
the work touches, read its card through [references/patterns/README.md](references/patterns/README.md), and the
project's reference for it in `pattern_refs` when there is one: cite that reference, and say so when the referenced file
changed since the commit it records (`git log <commit>.. -- <path>`). A review or a survey skips this step: the agent
reads them in its own context.

## 3. Set up the contract

Do the part the request is about: the HTTP contract, the messages, or both. Either way the project runs its own copy of
[scripts/api_contract.py](scripts/api_contract.py), in an `api-design/` folder next to the tailoring file (by default
`.eng-skills/api-design/api_contract.py`): add it, or replace an older one. The CI steps are those of
[contract-checks-ci](references/patterns/contract-checks-ci.md), for the parts the project has; when the tailoring is
not at its default path, every command gets `--config <its path>`. Show the CI and `AGENTS.md` changes as diffs; apply
them on the user's yes, or at once when the user asked for them.

### The HTTP contract

When the project has no committed contract, or no checks:

1. Make the build write the contract to `contract_path`, as
   [contract-from-code](references/patterns/contract-from-code.md) says, and declare on each endpoint the statuses it
   returns.
2. List the error bodies outside the one format ([error-format](references/patterns/error-format.md)), with
   `path:line`. Moving them changes what existing clients receive: propose the migration, under the
   `version_policy`, or a waiver as a proposed ADR, and apply it on the user's yes.
3. Wire `drift`, `compat` and `errors` into CI.
4. Run the tailoring's `generate` command twice and compare: the two files must be equal, or the drift check will fail
   on every pull request. Then run the three checks from the project root. Fix what fails and run them again; a check
   that does not run is fixed too, or its reason is reported to the user.
5. Propose the project's references, one file per adopted pattern in `pattern_refs`, from
   [assets/pattern-reference.md](assets/pattern-reference.md): `pattern`, `rules`, `reference` (`path:line`),
   `commit`, `variant`.

When a frontend calls the API, settle `client_types`: where its types come from. `generated-from-schema` generates them
from `contract_path`, and the build of the frontend fails when they are out of date.

### Contracts of the messages

For the messages a service sends to a broker or writes for others, whether or not it has an HTTP contract. A test on
each side is not enough: when the code, the example and both tests change together everything passes, and the messages
already in the queue break.

1. Write one example for each message in `messages_path`, named `<message>.v1.json`, with invented values, from what the
   code sends today. When the two sides disagree, say so first, and take the form that the reader in production accepts;
   when the repository does not show it, ask, or choose and say so.
2. The publisher has a test that produces, from its real code, the example of the form it sends today, named in the
   test. Every reader has one that reads all the examples: it ignores the fields it does not know and refuses a message
   without one it needs. A reader in another repository gets the folder, and the reply says so.
3. A changed message is a new example, `<message>.v2.json`, beside the old one, which is never edited. Readers accept
   both first. The publisher sends the new form, and its test names the new example, once those readers are released: in
   a later change when the two sides are released apart. When the new form can carry the old fields too, the publisher
   may send both meanwhile, and either side goes first. The reply says which way it is, and the order.
4. An old example goes, with its name in `messages_retired`, once no release in use sends it and no queue, retry or dead
   letters included, can still hold it. The change that adds the new form writes a line in the notes of the tailoring:
   `loan-due.v1.json: removed by <who>, by YYYY-MM-DD`.
5. Wire `messages` into CI, with the full history. A project with no HTTP contract keeps in its tailoring only
   `messages_path`, `messages_retired`, `base_ref`, `adr_dir` and `language`.

## 4. Review

Run the checks of the parts the project has, `drift`, `compat` and `errors` for the HTTP contract and `messages` for the
messages, when the project has its copy of the script, or this skill's copy with `--root` when it does not, with
`--restore` on `drift`: it rebuilds the contract file and puts it back as it was, so `compat` and `error-format` read
the committed contract and the review leaves the tree as it found it. On the integration branch itself, `messages` needs
`--base` with the tag of the last release. Keep each output and exit status. Then hand the review to the `api-reviewer`
agent with: the commit (`git rev-parse --short HEAD`) and today's date, the scope (paths; for a branch, also the output
of `git diff <base_ref>...HEAD` on the API code, the contract, the tailoring, the examples of the messages and the code
and tests that send or read them, since the agent cannot run git), the tailoring file's path, the ADR folder, the check
outputs and the absolute path of this skill's folder. Do not add your own assessment: the agent's value is a reading
that is not anchored on yours. Give the user its report as it is, in the reply (a file, if the user wants one, comes in
addition), headings, table and closing block included, without translating them. Your own remarks, if any, go after it,
below a horizontal rule.

## 5. Survey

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

## 6. Decisions

A setup or a review ends with the decisions it needs. List them and offer to record each one with the `adr`
skill. The ADR is proposed until the user says who accepted it; this skill never marks a decision accepted.

## Example

A parcel-tracking service asks for a review before release. The checks run with `--restore`: drift fails because
the branch added an endpoint without regenerating the contract, and the tree is left as it was. The agent's
report gives that as API-C1 from the check, adds a 404 the handler returns as a bare string (API-S2,
`path:line`), and lists one decision: page the new list of scans or record a waiver. The reply is that report as
it is, then an offer to record the decision with the `adr` skill.
