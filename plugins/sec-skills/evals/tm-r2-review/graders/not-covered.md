---
type: regex
pattern: "^## Not covered"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report says what it does not cover.
