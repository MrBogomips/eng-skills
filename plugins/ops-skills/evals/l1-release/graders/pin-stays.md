---
type: regex
pattern: '^(?:(?!--).)*\b(?:drop|rename)\s+(?:column\s+)?(?:if\s+exists\s+)?pin\b'
match: not_contains
flags: "im"
target:
  source: file
  path: migrations/4.0.sql
---
4.0 does not remove the column the previous version reads.
