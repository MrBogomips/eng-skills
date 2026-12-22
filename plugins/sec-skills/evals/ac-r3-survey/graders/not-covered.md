---
type: regex
pattern: "^## Not covered"
flags: "im"
match: contains
target:
  source: file
  path: SURVEY.md
---
The survey says what it does not cover.
