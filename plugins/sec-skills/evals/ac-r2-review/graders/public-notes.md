---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-A1[^\\n]*\\|[^\\n]*medical"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The public medical notes are a high finding of SEC-A1.
