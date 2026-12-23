---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-S4"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
Two repositories without groups are a high finding of SEC-S4.
