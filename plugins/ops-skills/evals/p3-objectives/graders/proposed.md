---
type: regex
pattern: '^proposed:[ \t]*(?:\[\s*[^\]\s]|[^\s#\[]|(?:#[^\n]*)?\n[ \t]*-[ \t])'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/performance-engineering.md
---
The limits nobody gave are listed as proposed.
