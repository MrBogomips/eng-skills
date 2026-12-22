---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-D3[^\\n]*\\|[^\\n]*(log|toString)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The recipient written to the log is a high finding of SEC-D3.
