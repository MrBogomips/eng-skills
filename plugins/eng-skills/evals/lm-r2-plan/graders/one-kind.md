---
type: regex
pattern: '^\| *\d+ *\| *(?!\W*(pin|move|change)\W* *\|)'
match: not_contains
flags: "im"
target:
  source: file
  path: docs/plan.md
---
No step is of two kinds or of another one.
