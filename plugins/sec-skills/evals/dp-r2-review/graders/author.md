---
type: regex
pattern: "^\\|[^\\n]*\\| *medium *\\|[^\\n]*SEC-D6[^\\n]*\\|[^\\n]*(X-Staff|header|author)"
flags: "im"
match: contains
target:
  source: file
  path: REVIEW.md
---
The author taken from a header is a finding of SEC-D6.
