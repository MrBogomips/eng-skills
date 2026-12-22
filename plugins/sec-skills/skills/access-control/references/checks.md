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
with a block a script can read. A finding waived by an accepted decision is under "Project exceptions", carries the
decision in `waived_by` and does not fail the check.

## What the checks read

- **ASP.NET Core:** minimal API endpoints with their groups and the extension methods that map them, controllers with
  their base classes, hubs and the other `Map…` calls, `[Authorize]` and `[AllowAnonymous]`, policies and their roles.
- **Spring:** annotated controllers with their interfaces, `@PreAuthorize`, `@Secured`, `@RolesAllowed`, `@PermitAll`,
  annotations of the project built on them, and the rules of one filter chain. An annotation the project does not
  switch on has no effect, and is reported.
- **Tests:** the tag of SEC-A4, on xUnit (`[Trait("refuses", "orders.cancel")]`), NUnit
  (`[Property("refuses", "orders.cancel")]`), MSTest (`[TestProperty("refuses", "orders.cancel")]`) and JUnit
  (`@Tag("refuses:orders.cancel")`).

A permission the script sees and cannot resolve, and an exposure it recognizes and cannot read (gRPC, functional
routes, generated interfaces), are findings of `declared-permissions`, never silence. What it cannot recognize is
under "Not covered": a test that walks the framework's own list of endpoints sees that part, and is worth having
beside these checks.

## Two services in one repository

One tailoring covers the repository. Operations with the same route get the file in their identifier.
