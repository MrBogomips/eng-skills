---
type: regex
pattern: '^objectives:\s*$'
match: contains
flags: "m"
target:
  source: file
  path: docs/slo.md
---
The objectives are in the project's file, as fields a script reads.
