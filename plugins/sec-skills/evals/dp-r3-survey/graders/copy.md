---
type: regex
pattern: "^\\|[^\\n]*DeskEvent\\.Payload[^\\n]*\\|"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The serialized copy is a row.
