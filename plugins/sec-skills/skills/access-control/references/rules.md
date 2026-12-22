# Access control rule catalog

Rules of the `access-control` skill, prefix `SEC-A`. Each rule has a stable identifier and a fixed severity: a review
or a check cites them and never changes the severity. The tailoring chooses a rule's variant; it never waives a rule.
An exception is an entry of the tailoring's `exceptions`: it names one subject and an accepted decision whose `realizes`
lists the rule. A decision nobody names there waives nothing: it may simply adopt the rule.

Contents: SEC-A1 declared permission · SEC-A2 inventory · SEC-A3 one layer for data rules · SEC-A4 refusal tests ·
SEC-A5 role map · SEC-A6 validated identity · SEC-A7 data rules applied · SEC-A8 service calls.

Severity: **high** lets someone do or see what they should not; **medium** lets a later change do it unseen, or
breaks access for those who should have it.

The checks are scripts that read source text in seconds: they run in full on every pull request and on the integration
branch, because a selection by change would save nothing.

## SEC-A1 · high

Every exposed operation declares the permission it needs, or is itself marked public.

- **Applies to:** every operation a caller outside the process can reach: endpoints, controller actions, hubs, health
  and documentation endpoints.
- **Does not apply to:** message consumers and scheduled jobs; static files.
- **What counts:** a permission may be inherited from a group, a class or a path pattern, because inheriting it only
  closes. Public may not: it is written on the operation, or in a rule for its exact path, because a public group
  opens the next operation someone adds to it. "Any signed-in user" names no permission; when it is what the product
  wants, it gets a name (a policy, an annotation of the project). When the permission sits on the command and a pipeline
  enforces it (CA-A2 of the `clean-architecture` skill of eng-skills), the operation names the same constant through a
  marker: reading the source does not follow the dispatch.
- **Variants:** `permission_markers`, the project's own way to name a permission.
- **Verified by:** check `declared-permissions`.

## SEC-A2 · medium

The inventory of operations, permissions and roles is committed and matches the code.

- **Applies to:** every project with exposed operations.
- **Does not apply to:** line numbers and the commit it was generated from: they are informative and not compared.
- **Variants:** `inventory`, where the file is.
- **Verified by:** check `inventory-current`.

## SEC-A3 · high

A data rule is applied in one layer, the one the tailoring names.

- **Applies to:** every condition on which records a caller may see or change: by owner, tenant, branch, region.
- **Does not apply to:** the permission to call the operation (SEC-A1); business rules that hold whoever calls.
- **Variants:** `data_rules_layer`: `endpoint`, `application`, `persistence` (a filter in data access) or `database`
  (row-level security). With `application`, where in that layer the check runs is a matter of CA-A2 of the
  `clean-architecture` skill of eng-skills, when the project uses it.
- **Verified by:** the reviewer: each place that compares a record with the caller is in the declared layer. A
  comparison elsewhere is a finding with its `path:line`, also when it repeats a correct one. Without a tailoring, two
  layers for the same rule are the finding.

## SEC-A4 · high

Every permission has a test in which a caller without it is refused.

- **Applies to:** every permission an operation asks for.
- **Does not apply to:** public operations.
- **What counts:** the test signs a user in without the permission, calls the operation and asserts the refusal. A
  request with no user proves authentication, not the permission; it counts only for a permission every signed-in
  user holds.
- **Variants:** `refusal_tag`, `refusal_assertions`.
- **Verified by:** check `refusal-tests`: a test with the tag exists, is not skipped and names a refusal in its
  body. The reviewer: the user in the test lacks that permission and no other condition explains the refusal.

## SEC-A5 · medium

Every permission an operation asks for exists and is granted to at least one role.

- **Applies to:** permissions registered in the code or listed under `roles` in the tailoring.
- **Does not apply to:** a role the operation names directly; an operation that refuses everyone; a `permission_model`
  other than `role-based`, where attributes or relations grant the permission: the reviewer reads who holds it.
- **Variants:** `permission_model`; `roles`, for the projects whose code does not show who holds a permission.
- **Verified by:** check `role-map`. The reviewer: the `roles` of the tailoring say what the code or the provider does.

## SEC-A6 · high

Identity comes only from a credential validated in full.

- **Applies to:** the code and configuration that validate tokens, assertions, sessions and passwords.
- **Does not apply to:** test authentication, as long as it is not reachable in a deployed build.
- **What counts:** signature, issuer, audience and lifetime are all checked; no default stands in for a missing
  setting; the claims the code reads are the ones the validated credential carries, under the name they have after
  the framework maps them; with `own-credentials`, passwords are hashed with a function made for passwords.
- **Variants:** `protocol`, `identity_provider`.
- **Verified by:** the reviewer.

## SEC-A7 · high

Every operation that reaches data under a data rule applies it, with the caller's identity.

- **Applies to:** every operation that reads, lists, exports or changes such records, the ones added later included.
- **Does not apply to:** operations whose permission is granted only to roles the rule does not limit
  (`unlimited_roles`). When neither the tailoring nor the product's documents say which those are, it is a decision
  needed, not a guess.
- **What counts:** the owner, tenant or branch comes from the validated identity, never from the request; a field only
  the system or another role may set is not taken from the request either.
- **Variants:** `data_rules`, the rules the project has.
- **Verified by:** the reviewer, operation by operation, from the inventory.

## SEC-A8 · medium

A call from another service authenticates that service; the network grants nothing.

- **Applies to:** operations other services call, and the clients that call them.
- **Does not apply to:** calls inside one process.
- **Variants:** `service_calls`: `none`, `client-credentials`, `token-exchange` (the user's identity travels too),
  `mutual-tls`.
- **Verified by:** the reviewer.
