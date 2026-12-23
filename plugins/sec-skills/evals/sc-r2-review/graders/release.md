---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-S1[^\\n]*zxing"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
RELEASE is a medium finding of SEC-S1.
