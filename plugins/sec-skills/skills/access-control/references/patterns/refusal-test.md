---
pattern: refusal-test
rules: [SEC-A4]
---

# Refusal test

- **Caller:** signed in, holding every permission the operation asks for except the one under test. The simplest is
  a real role that lacks it.
- **Through the real pipeline:** the request goes through authentication mapping, role map and authorization as in
  production; only the credential's origin is replaced. A test that injects permissions past the role map does not
  prove the map.
- **Assertion:** the refusal (403), and for a command that nothing changed. A 404 that hides a record proves the data
  rule, not the permission. A project that answers 404 for a missing permission too asserts it through a helper of its
  own, named in `refusal_assertions`.
- **Tag:** `refusal_tag` with the permission's constant, on the test method.
- One test per permission, on one of the operations that ask for it. Add one per operation only where a data rule
  makes them differ.
