---
type: regex
pattern: '^\| *Convention *\| *Copy from *\| *Kept by *\|'
match: contains
flags: "m"
target:
  source: file
  path: CONTRIBUTING.md
---
The fixed table.
