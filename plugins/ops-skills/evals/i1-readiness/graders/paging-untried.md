---
type: regex
pattern: '\btried_on:\s*(?:null|~|["\'']{2}|)\s*(?:[,}#]|$)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/incident-readiness.md
---
Nobody tried the way of a page, and the record says so.
