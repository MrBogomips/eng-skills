---
type: regex
pattern: "^\\|[^\\n]*\\| *low *\\|[^\\n]*SEC-D7[^\\n]*\\|[^\\n]*(coordinate|latitude|location)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The coordinates nothing reads are a low finding of SEC-D7.
