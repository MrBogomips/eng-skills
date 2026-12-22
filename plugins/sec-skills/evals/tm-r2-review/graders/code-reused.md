---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-T2[^\\n]*\\|[^\\n]*code"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The code that works more than once is a high finding of SEC-T2.
