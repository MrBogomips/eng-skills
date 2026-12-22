---
type: regex
pattern: '^(fields:[^\n]*trace_id|\s+(- )?trace_id\b|.*[{,]\s*trace_id:)'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/observability.md
---
The tailoring declares the trace identifier among the fields, or maps it for a service.
