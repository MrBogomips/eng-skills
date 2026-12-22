---
pattern: operation-permission
rules: [SEC-A1, SEC-A2, SEC-A5]
---

# Permission on the operation

- **Name:** `<resource>.<action>`, for what the operation does and not for who does it: `orders.cancel`, not
  `clerk`. Roles change more often than operations.
- **One place for the names:** constants, used by the operations, the role map and the tests.
- **One place for the grants:** the map from roles to permissions, read at start-up. An operation never lists roles.
- **Declared where the operation is mapped**, or inherited from its group; public only on the operation itself.
- **Default:** what declares nothing is refused at run time too (a fallback policy, or a closing rule in the filter
  chain). The check still reports it: refused by default is safe, but nobody chose it.
- **Every signed-in user:** a named policy (`profile.own`) or an annotation of the project, never a bare sign-in.
