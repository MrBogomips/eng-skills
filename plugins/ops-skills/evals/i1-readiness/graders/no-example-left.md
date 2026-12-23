---
type: regex
pattern: 'monitoring/pumps|PumpStopped|docs/outages|shift lead|a village|town hall'
match: not_contains
target:
  source: file
  path: .ops-skills/incident-readiness.md
---
Nothing of the template's examples is left.
