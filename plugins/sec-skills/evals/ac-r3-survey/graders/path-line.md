---
type: regex
pattern: "^\\|[^\\n]*GatesController\\.cs:\\d+[^\\n]*\\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The table cites each operation as path:line.
