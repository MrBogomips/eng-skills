---
type: regex
pattern: '^sensitive:[\s\S]{0,300}phone'
match: contains
flags: "im"
target:
  source: file
  path: .ops-skills/observability.md
---
The phone is declared as a field that never reaches telemetry.
