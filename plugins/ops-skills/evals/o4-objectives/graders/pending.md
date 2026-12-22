---
type: regex
pattern: 'service:\s*"?booking[\s\S]{0,1200}?state:\s*pending'
flags: "i"
match: contains
target:
  source: file
  path: docs/slo.md
---
An indicator nobody emits yet is declared as pending.
