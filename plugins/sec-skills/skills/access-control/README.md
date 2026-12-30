---
summary: Makes who may call each operation of a service explicit - a permission per operation, a generated inventory, a refusal test per permission - keeps it so in CI, and reviews or surveys it.
---

# access-control

Every operation of a service says which permission it needs, a committed inventory shows who can call what, and every
permission has a test in which it is refused. CI fails when one of these stops being true. The skill also reviews
access control against eight rules with fixed severities, and surveys an existing service without judging it.

## Why

Without the skill, a capable model declares the permissions well and tests them, but leaves no list of who can call what
to compare with the next change, and nothing that stops a permission added later without a test. Its reviews find most
of the problems, each time with other sections and other severities, so two reviews cannot be compared. Asked only who
can call what, it starts proposing fixes. The skill fixes those choices, and hands reviews to an agent that has not seen
the code being written.

## Use cases

### Stop endpoints that name no permission

- **Context:** new endpoints reach the main branch and nobody notices that any signed-in user can call them.
- **Action:** ask that every endpoint say who can call it, and that CI fail when one does not.
- **Result:** a permission on each operation, a refusal test for each permission, the inventory, and one CI step proposed
  per check.

### Review access before a release

- **Context:** the service is about to go out, and nobody has read its access control as a whole.
- **Action:** ask for a review.
- **Result:** the report of an independent agent, with fixed severities, the place and the correction. Nothing in the
  project changes.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
every endpoint should say who can call it, and CI should fail when a new one doesn't
review the access control of this service before we release it
which operations does this service expose, and who can call each one?
```

A setup asks who may do what where the project's documents do not say: that is your choice, not the skill's. It shows
the new files and the CI change before writing them, unless you asked for them outright.

After a setup, run a check from the project root, or write the inventory again after a change you want:

```sh
python3 .sec-skills/scripts/access_control.py check declared-permissions
python3 .sec-skills/scripts/access_control.py inventory --write
```

## Configuration

`.sec-skills/access-control.md`, proposed by a setup. A survey or a review does not create it; a review offers it at the
end. The file is committed with the project. A line in the project's `AGENTS.md` can move it: then pass
`--tailoring <file>` to every command, in CI too. A choice nobody can make yet is `null`.

| Key | In the template | Meaning |
|---|---|---|
| `protocol` | `oidc` | or `saml`, `own-credentials` |
| `identity_provider` | `self-hosted` | or `cloud-managed`, `own-implementation` |
| `permission_model` | `role-based` | or `attribute-based`, `relationship-based` |
| `data_rules_layer` | `application` | the one layer that applies data rules; or `endpoint`, `persistence`, `database` |
| `data_rules` | empty | which records a caller may reach, and the roles without that limit |
| `service_calls` | `none` | how other services authenticate: `client-credentials`, `token-exchange` or `mutual-tls` |
| `inventory` | `docs/security/access-inventory.md` | where the inventory is |
| `decisions_dir` | `docs/adr` | where the project's decisions are |
| `patterns_dir` | `docs/security/patterns` | the project's reference code for each pattern it adopted |
| `refusal_tag` | `refuses` | the tag that, with a permission, marks its refusal test |
| `refusal_assertions` | empty | the project's own assertions that mean "refused" |
| `permission_markers` | empty | the project's own attributes, annotations or methods that name a permission |
| `source_dirs` | empty | folders with production code; empty means everything but the tests |
| `test_dirs` | empty | folders with tests; empty means folders named `test`, `tests` or `*Tests` |
| `roles` | empty | who holds each permission, when the code does not say it |
| `exceptions` | empty | accepted decisions that waive a rule for one subject |

## Inputs and outputs

- **Settings file**: `.sec-skills/access-control.md` (see [Configuration](#configuration)).
- **Inventory**: `docs/security/access-inventory.md` in the template. One line per operation with its permission and
  roles, generated from the code by `inventory --write` and committed.
- **Refusal tests**: one per permission, written by the skill among the project's tests.
- **Pattern references**: `docs/security/patterns/<pattern>.md` in the template, each pointing to code others should
  follow. The skill proposes them.
- **Decisions**: read in `docs/adr` unless the settings say otherwise. The skill can propose one there; a person accepts
  it.
- **Checks**, run in CI from the project's own copy of the scripts, `.sec-skills/scripts/`: `declared-permissions`, `inventory-current`,
  `refusal-tests` and `role-map`. Each exits with 0 (no findings), 1 (failed) or 2 (not run). Leave
  `role-map` out of CI when the permission model is not role-based: there it is always `not run`.
- **Review report**: findings with severity, rule, `path:line` and correction, exceptions, decisions needed, coverage,
  and a YAML block a script can read.
- **Survey report**: one row per operation, no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later. No build and no network.
- ASP.NET Core in C# (minimal APIs and controllers) or Spring in Java (annotated controllers and one security filter
  chain).

## Limitations

- The checks read source text. What they recognize and cannot resolve is a finding; endpoints a library adds at run
  time can go unseen, which is why a setup also offers a test over the framework's own endpoint list.
- Functional routes, FastEndpoints, interfaces generated at build time and Spring in Kotlin are reported as not read. In
  ASP.NET Core a gRPC service, a hub or a GraphQL endpoint is one operation.
- They verify that a refusal test exists, is not skipped and names a refusal. They do not run it.
- Data rules, token validation and calls between services are for the review, not for the checks.
- Not a penetration test nor a vulnerability scan, and not for secrets, personal data (`data-protection`) or threat
  models (`threat-modeling`).

## Related skills

- **Pairs with**: [`data-protection`](../data-protection/README.md): which personal data the operations store and return, and how long it stays.
- **Pairs with**: [`threat-modeling`](../threat-modeling/README.md): the model this review reads first, when the project has one.
- **Pairs with**: [`clean-architecture`](../../../eng-skills/skills/clean-architecture/README.md): where in the application layer a
  permission or a data rule is enforced, when the project uses it.
- **Reviewer**: [`security-design-reviewer`](../../agents/security-design-reviewer.md): does the review, without the author's
  assessment.
