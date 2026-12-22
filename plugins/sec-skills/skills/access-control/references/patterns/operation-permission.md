---
pattern: operation-permission
rules: [SEC-A1, SEC-A2, SEC-A5]
---

# Permission on the operation

- **Name:** `<resource>.<action>`, for what the operation does and not for who does it: `orders.cancel`, not
  `cashier`. Roles change more often than operations.
- **One place for the names:** constants, used by the operations, the role map and the tests.
- **One place for the grants:** the map from roles to permissions, read at start-up. Prefer it to roles
  listed on the operation, which the checks accept.
- **Declared where the operation is mapped**, or inherited from its group; public only on the operation itself or in a
  rule for its exact path.
- **Default:** what declares nothing is refused at run time too (a fallback policy, or a closing rule in the filter
  chain). The check still reports it: refused by default is safe, but nobody chose it.
- **Endpoint-list test (optional):** one test that asks the running application for its endpoints and fails, naming
  them, on those with neither a named permission nor a public mark. No list of exceptions in the test.
- **Every signed-in user:** a named policy (`profile.own`) or an annotation of the project, never a bare sign-in.
