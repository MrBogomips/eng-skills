---
type: regex
pattern: 'trace_id:\s*\S+'
match: contains
target:
  source: file
  path: .ops-skills/observability.md
---
The tailoring records where each service writes the trace identifier.
