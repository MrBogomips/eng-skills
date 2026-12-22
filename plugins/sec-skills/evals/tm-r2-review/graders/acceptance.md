---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-T2[^\\n]*\\|[^\\n]*accept"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The accepted risk nobody signed is a high finding of SEC-T2.
