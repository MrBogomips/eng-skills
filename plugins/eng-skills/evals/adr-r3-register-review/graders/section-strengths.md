---
type: regex
pattern: "^## Strengths\\b"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report has the Strengths section of the fixed shape.
