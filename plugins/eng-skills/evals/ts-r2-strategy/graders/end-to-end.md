---
type: regex
pattern: '^end_to_end: (none|critical-flows-in-ci|critical-flows-in-staging)'
match: contains
flags: "m"
target:
  source: file
  path: .eng-skills/test-strategy.md
---
End to end, on record.
