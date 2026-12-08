---
type: regex
pattern: "Commit: *[0-9a-f]{7}"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The header gives the commit read.
