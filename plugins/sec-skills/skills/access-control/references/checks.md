---
checks:
  - id: declared-permissions
    run: "python3 .sec-skills/scripts/access_control.py check declared-permissions"
    rules: [SEC-A1]
  - id: inventory-current
    run: "python3 .sec-skills/scripts/access_control.py check inventory-current"
    rules: [SEC-A2]
  - id: refusal-tests
    run: "python3 .sec-skills/scripts/access_control.py check refusal-tests"
    rules: [SEC-A4]
  - id: role-map
    run: "python3 .sec-skills/scripts/access_control.py check role-map"
    rules: [SEC-A5]
---

# Access control checks

Each check runs with one command from the project root, on the copy of the skill's scripts in `.sec-skills/scripts/`,
so that it runs in CI without the plugin. Python 3.9 or later; no build, no network.

| Exit status | Outcome printed | Meaning |
|-------------|-----------------|---------|
| 0 | `no findings on the rules verified` | the check ran and found nothing on the rules it verifies |
| 1 | `failed` | at least one finding |
| 2 | `not run: <reason>` | no tailoring, no supported stack, no operation found, a value or a file it cannot use |

Every report opens with what it does not cover, lists the rules it verifies and those it leaves to others, and ends
with a block a script can read. `role-map` is `not run` when `permission_model` is not `role-based`: leave it out of CI
there. A finding waived by an accepted decision is under "Project exceptions", carries the
decision in `waived_by` and does not fail the check.

## What the checks read

- **ASP.NET Core:** minimal API endpoints with their groups and the extension methods that map them, controllers with
  their base classes, hubs and the other `Map…` calls, `[Authorize]` and `[AllowAnonymous]`, policies and their roles.
  In a nested block, such as an `if`, a call that asks for a permission does not count: it may not run. What a
  conventional route asks holds only for actions without a route attribute. Static files are not operations.
- **Spring:** annotated controllers with their interfaces, `@PreAuthorize`, `@Secured`, `@RolesAllowed`, `@PermitAll`,
  annotations of the project built on them, the rules of one filter chain with its `securityMatcher`, and the paths
  `web.ignoring()` takes away from it. An annotation the project does not switch on has no effect, and is a finding.
- **Tests:** source text only, never a run. The tag of SEC-A4, on xUnit (`[Trait("refuses", "orders.cancel")]`), NUnit
  (`[Property("refuses", "orders.cancel")]`), MSTest (`[TestProperty("refuses", "orders.cancel")]`) and JUnit
  (`@Tag("refuses:orders.cancel")`).

These are findings of `declared-permissions`, never silence:

- a permission the script sees and cannot resolve, or one compiled only under `#if`;
- a handler it cannot find, because its attributes may open the endpoint;
- a route known only from the configuration, or filter chain rules written by another method, when the rules differ;
- an exposure it recognizes and cannot read: functional routes, generated interfaces, JAX-RS, servlets, Spring in
  Kotlin;
- a mapping attribute or annotation it could not attribute to an operation;
- a file in which a comment, a string or a bracket is never closed, because what follows was not read.

A gRPC service, a hub or a GraphQL endpoint is one operation, with the attributes of its class. A method in it marked
`[AllowAnonymous]` is a finding; what the other methods declare is not read, and the report says so.

The files are those git tracks or would add, submodules included, except in hidden folders. Without git, tool folders
and build output (`bin` and `obj` beside a `.csproj`, `target` beside a `pom.xml`, `build` and `out` beside a Gradle
file) are skipped by name. A symbolic link to source files outside the project stops the checks. A folder in
`source_dirs` or `test_dirs` that does not exist stops the checks.

What the script cannot recognize is
under "Not covered": a test that walks the framework's own list of endpoints sees that part, and is worth having
beside these checks.

## Permissions in the inventory

| Written | Meaning |
|---------|---------|
| `orders.cancel` | one permission |
| `roles:admin,cashier` | any of these roles, named on the operation |
| `a + b`, `a \| b` | both; either |
| `public` | no identity asked |
| `signed-in` | any identity, no permission named |
| `nobody` | every call is refused |
| `none`, `unknown` | nothing declared; declared and not resolved |

`where` and `generated_from` follow every edit and are not compared.

## Decisions an exception can name

A Markdown file under `decisions_dir` with a front matter that holds `id` (as `exceptions` writes it), `status` and
`realizes`, a list that contains the rule. After the day in `until`, when it has one, it waives nothing. A proposal has
`status: proposed` and waives nothing: write `accepted` only after a person has accepted it. An ADR has these keys; a
file written by hand counts the same.

## Two services in one repository

One tailoring covers the repository. Each project that starts a service is read with the projects it references
(`.csproj`, `pom.xml` or Gradle file), so that a service never lends another its policies, filter chain or defaults.
Operations with the same route get the file in their identifier.
