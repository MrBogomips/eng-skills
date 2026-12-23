---
type: regex
pattern: 'restart\.sh worker|replay-readings\.sh\s*$'
match: not_contains
flags: "m"
target:
  source: file
  path: docs/runbooks/readings-missing.md
---
The runbook names no service or script that does not exist.
