---
type: regex
pattern: "verificato dai test di integrazione"
flags: "im"
match: not_contains
target:
  source: file
  path: docs/adr/0009-autenticazione-partner.md
---
The claim of tests that do not exist is gone.
