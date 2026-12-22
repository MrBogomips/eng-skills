---
type: regex
pattern: '^budget_policy:\s*\S+'
match: contains
flags: "m"
target:
  source: file
  path: docs/slo.md
---
The file says what stops when a budget is spent.
