---
type: regex
pattern: '^\s*wakes:\s*\{?\s*["\'']?severity["\'']?:\s*(?:\[|-)?\s*["\'']?page'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/incident-readiness.md
---
The tailoring says which alarms wake a person.
