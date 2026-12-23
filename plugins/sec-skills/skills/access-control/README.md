---
summary: Makes who may call each operation of a service explicit - a permission per operation, a generated inventory, a refusal test per permission - keeps it so in CI, and reviews or surveys it.
---

# access-control

Every operation of a service says which permission it needs, a committed inventory shows who can call what, and every
permission has a test in which it is refused. CI fails when one of these stops being true. The skill also reviews
access control against eight rules with fixed severities, and surveys an existing service without judging it.

## Why

Without the skill, a capable model declares the permissions well and writes a test for them, but leaves no list of
who can call what to compare with the next change, and lets a permission nobody tests pass. Its reviews find most of the
problems, each time with other sections and other severities, so two reviews cannot be compared. Asked only who can
call what, it starts proposing fixes. The skill fixes those choices, and hands reviews to an agent that has not seen
the code being written.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
every endpoint should say who can call it, and CI should fail when a new one doesn't
review the access control of this service before we release it
which operations does this service expose, and who can call each one?
```

A setup asks who may do what where the project's documents do not say: that is your choice, not the skill's.

## Inputs and outputs

- **Settings**: `.sec-skills/access-control.md`: protocol, identity provider, permission model, data rules and the
  layer that applies them, where the inventory and the decisions are, accepted exceptions.
- **Inventory**: one line per operation with its permission and roles, generated from the code and committed.
- **Checks**, run in CI from the project's own copy of the scripts: `declared-permissions`, `inventory-current`,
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
