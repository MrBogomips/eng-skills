---
type: regex
pattern: 'state:\s*pending'
match: contains
target:
  source: file
  path: docs/slo.md
---
An indicator nobody emits yet is declared as pending.
