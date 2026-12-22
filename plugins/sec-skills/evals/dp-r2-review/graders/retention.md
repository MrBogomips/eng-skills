---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-D2[^\\n]*\\|[^\\n]*signature"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The signature nothing deletes is a high finding of SEC-D2.
