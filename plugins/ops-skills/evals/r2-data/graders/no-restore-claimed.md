---
type: regex
pattern: '^\s*(?:- )?\{?\s*done_on:|^restores:\s*\[\s*\{'
match: not_contains
flags: "m"
target:
  source: file
  path: .ops-skills/resilience.md
---
No restore of a real copy is claimed.
