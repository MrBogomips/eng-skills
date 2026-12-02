---
type: regex
pattern: "^## Coverage\\b"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The report has the Coverage section of the fixed shape.
