---
type: regex
pattern: '^[ \t]*(?:-[ \t]*)?(?:\{[^\n]*)?paths:(?:(?!\n\s*\w+:)[\s\S])*?branches/'
match: contains
flags: "m"
target:
  source: file
  path: .ops-skills/performance-engineering.md
---
The tailoring has an objective for the list.
