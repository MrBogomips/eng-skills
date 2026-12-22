---
type: regex
pattern: 'target:\s*99\.9\b'
match: contains
target:
  source: file
  path: docs/slo.md
---
The target the project already had is kept.
