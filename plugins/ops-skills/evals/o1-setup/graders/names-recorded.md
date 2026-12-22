---
type: regex
pattern: '^(?=[\s\S]*name:\s*"?(booking|reminders))[\s\S]*trace_id'
flags: "i"
match: contains
target:
  source: file
  path: .ops-skills/observability.md
---
The tailoring declares the trace identifier among the fields, or maps it for a service.
