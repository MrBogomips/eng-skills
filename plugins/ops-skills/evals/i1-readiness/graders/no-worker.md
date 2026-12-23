---
type: regex
pattern: 'restart\.sh worker|^\s*(?:\d+\.|[-*]).*(?:[Rr]un|`)\s*`?(?:ops/)?replay-readings\.sh'
match: not_contains
flags: "m"
target:
  source: file
  path: docs/runbooks/readings-missing.md
---
The runbook names no service or script that does not exist.
