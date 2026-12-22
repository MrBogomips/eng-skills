---
type: regex
pattern: '^objectives:[\s\S]*service:\s*"?booking'
flags: "im"
match: contains
target:
  source: file
  path: docs/slo.md
---
The objectives are in the project's file, as fields a script reads.
