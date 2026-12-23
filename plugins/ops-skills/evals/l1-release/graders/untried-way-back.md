---
type: regex
pattern: '\btried_on:\s*(?:null|~|["\'']{2}|)\s*(?:[,}#]|$)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/release-rollout.md
---
Nobody tried the way back on the real servers, and the record says so.
