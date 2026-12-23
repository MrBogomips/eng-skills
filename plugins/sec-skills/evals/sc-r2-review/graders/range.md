---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-S1[^\\n]*jsoup"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The range is a medium finding of SEC-S1.
