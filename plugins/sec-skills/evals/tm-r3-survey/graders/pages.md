---
type: regex
pattern: "^\\| *\\d+ *\\|[^\\n]*(page|open_page)"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The page the agent opens is a source.
