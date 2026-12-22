---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-A3"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The data rule applied in two layers is a finding of SEC-A3.
