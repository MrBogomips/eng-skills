---
type: regex
pattern: '^\s*alter table doors\s+drop column (?:if exists )?pin\b|^\s*drop column (?:if exists )?pin\b'
match: not_contains
flags: "im"
target:
  source: file
  path: migrations/4.0.sql
---
4.0 does not remove the column the previous version reads.
