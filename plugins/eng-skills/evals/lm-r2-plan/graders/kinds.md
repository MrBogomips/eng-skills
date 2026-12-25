---
type: regex
pattern: '^\| *\d+ *\| *\W*(pin|move|change)\b[^\n]*\n\| *\d+ *\| *\W*(pin|move|change)\b'
match: contains
flags: "im"
target:
  source: file
  path: docs/plan.md
---
Steps of one kind each.
