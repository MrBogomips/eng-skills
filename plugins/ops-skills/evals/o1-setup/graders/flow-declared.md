---
type: regex
pattern: '^flows:\s*\n\s*-'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/observability.md
---
The tailoring declares a flow to follow.
