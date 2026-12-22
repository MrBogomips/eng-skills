---
type: regex
pattern: '^flows:[\s\S]{0,400}service:\s*"?(booking|reminders)'
flags: "im"
match: contains
target:
  source: file
  path: .ops-skills/observability.md
---
The tailoring declares a flow to follow.
