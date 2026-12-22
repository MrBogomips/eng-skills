---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-D4"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The entity returned whole is a high finding of SEC-D4.
