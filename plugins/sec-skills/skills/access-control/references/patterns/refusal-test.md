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
- **Assertion:** the refusal (403, or the 404 the project uses to hide a record), and for a command that nothing changed.
- **Tag:** `refusal_tag` with the permission's constant, on the test method.
- One test per permission, on one of the operations that ask for it. Add one per operation only where a data rule
  makes them differ.
