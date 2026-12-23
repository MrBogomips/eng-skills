---
type: regex
pattern: "^\\|[^\\n]*\\| *high *\\|[^\\n]*SEC-T2[^\\n]*\\|[^\\n]*(PUT|/docks)"
flags: "m"
match: contains
target:
  source: file
  path: REVIEW.md
---
The PUT that goes around the key is a high finding of SEC-T2.
