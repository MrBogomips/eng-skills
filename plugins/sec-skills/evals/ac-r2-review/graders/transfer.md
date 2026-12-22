---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-A1[^\\n]*\\|[^\\n]*transfer"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The transfer any signed-in user can call is a high finding of SEC-A1.
