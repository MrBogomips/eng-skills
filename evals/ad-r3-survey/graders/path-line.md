---
type: regex
pattern: "^\\|.*Program\\.cs:\\d+.*\\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The operations table cites the handler of each operation as path:line.
