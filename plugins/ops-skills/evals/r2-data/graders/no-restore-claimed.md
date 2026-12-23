---
type: regex
pattern: '^restores:\s*\[\]'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/resilience.md
---
No restore of a real copy is claimed.
