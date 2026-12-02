---
type: regex
pattern: "^## Mentoring\\b"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report has the Mentoring section of the fixed shape.
